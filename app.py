import asyncio
import base64
import binascii
import csv
import io
import json
import os
import re
import sqlite3
from secrets import compare_digest
from urllib.parse import urlsplit
from contextlib import closing
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from chat_export import conversation_pdf
from excel_export import result_workbook
from document_engine import documented_limit, duration_excerpt, explicit_exclusion, extract, historical_scope, reporting_excerpt, select_evidence, validated_claims
from table_engine import (
    QueryError, catalog, explain, lookup_reference_keys, plan, planner_schema, real_literal_division, run_select,
    sql_uses_references,
)

from workspace_features import chart_from_result, chart_kind, grounded_return_fee, recorded_in_store_activity

ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("VOLTKART_DATABASE") or ROOT / "data" / "sources.db").resolve()
PUBLIC_ORIGIN = (os.environ.get("VOLTKART_PUBLIC_ORIGIN") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
DEMO_PASSWORD = os.environ.get("VOLTKART_DEMO_PASSWORD", "")
allowed_hosts = ["127.0.0.1", "localhost", "testserver"]
if PUBLIC_ORIGIN or os.environ.get("RENDER") == "true":
    origin = urlsplit(PUBLIC_ORIGIN)
    if origin.scheme != "https" or not origin.hostname or origin.username or origin.path or origin.query or origin.fragment:
        raise RuntimeError("Set a valid HTTPS origin for the hosted demo.")
    if len(DEMO_PASSWORD) < 16:
        raise RuntimeError("Set VOLTKART_DEMO_PASSWORD to at least 16 characters for the hosted demo.")
    if not os.environ.get("VOLTKART_DATABASE"):
        raise RuntimeError("Set VOLTKART_DATABASE to the SQLite path on the hosted disk.")
    allowed_hosts = [origin.hostname]
app = FastAPI(title="VoltKart")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts, www_redirect=False)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@app.middleware("http")
async def protect_workspace(request: Request, next_handler):
    if PUBLIC_ORIGIN and not (request.method == "GET" and request.url.path == "/healthz"):
        scheme, _, encoded = request.headers.get("authorization", "").partition(" ")
        credentials = b""
        if scheme.casefold() == "basic":
            try:
                credentials = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError):
                pass
        expected = ("reviewer:" + DEMO_PASSWORD).encode("utf-8")
        if not compare_digest(credentials, expected):
            return JSONResponse(
                {"detail": "Reviewer login required."}, status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="VoltKart reviewer demo", charset="UTF-8"'},
            )
    if request.method in {"POST", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin and origin != (PUBLIC_ORIGIN or str(request.base_url).rstrip("/")):
            return JSONResponse({"detail": "This request must come from the VoltKart workspace."}, status_code=403)
        if request.url.path == "/api/sources":
            length = request.headers.get("content-length")
            if length and length.isdecimal() and int(length) > MAX_UPLOAD_BYTES + 65_536:
                return JSONResponse({"detail": "Uploads may be at most 10 MB."}, status_code=413)
    return await next_handler(request)


def connect():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE IF NOT EXISTS uploads ("
        "id TEXT PRIMARY KEY, filename TEXT NOT NULL, row_count INTEGER NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS dictionaries (filename TEXT PRIMARY KEY, body TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS table_turns (id INTEGER PRIMARY KEY, "
        "chat_id TEXT NOT NULL, prompt TEXT NOT NULL, answer TEXT NOT NULL, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS table_turns_chat ON table_turns(chat_id, id)")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS documents (filename TEXT PRIMARY KEY, payload TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS workspace_chats (id TEXT PRIMARY KEY, created_at TEXT NOT NULL "
        "DEFAULT CURRENT_TIMESTAMP, deleted INTEGER NOT NULL DEFAULT 0)"
    )
    connection.execute("CREATE TABLE IF NOT EXISTS chat_titles (id TEXT PRIMARY KEY, title TEXT NOT NULL)")
    return connection


def parse_csv(content):
    reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    columns = next(reader, [])
    if not columns or any(not name.strip() or "\x00" in name for name in columns):
        raise ValueError("Provide a CSV with nonempty column names.")
    if len({name.casefold() for name in columns}) != len(columns):
        raise ValueError("CSV column names must be unique.")
    if len(columns) > 1000:
        raise ValueError("CSV files may have at most 1,000 columns.")

    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(columns):
            raise ValueError(f"CSV line {reader.line_num} has the wrong number of fields.")
        rows.append(row)
    return columns, rows


def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'


def save_csv(filename, columns, rows):
    source_id = uuid4().hex
    table = f"source_{source_id}"
    definitions = ", ".join(f"{quote_identifier(name)} TEXT" for name in columns)
    placeholders = ", ".join("?" for _ in columns)
    with closing(connect()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        matches = connection.execute(
            "SELECT id, row_count FROM uploads WHERE filename = ?", (filename,)
        ).fetchall()
        for match in matches:
            prior_table = f"source_{match['id']}"
            prior_columns = [column[1] for column in connection.execute(f"PRAGMA table_info({prior_table})")]
            if prior_columns == columns and match["row_count"] == len(rows):
                prior_rows = connection.execute(f"SELECT * FROM {prior_table} ORDER BY rowid")
                if all(tuple(old) == tuple(new) for old, new in zip(prior_rows, rows, strict=True)):
                    return {"id": match["id"], "filename": filename, "row_count": len(rows)}
        if matches:
            raise HTTPException(409, "A different table already uses this filename. Rename the new CSV and try again.")
        connection.execute(f"CREATE TABLE {table} ({definitions})")
        connection.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
        connection.execute(
            "INSERT INTO uploads VALUES (?, ?, ?)", (source_id, filename, len(rows))
        )
    return {"id": source_id, "filename": filename, "row_count": len(rows)}


@app.get("/healthz", include_in_schema=False)
def health():
    with closing(connect()) as connection:
        connection.execute("SELECT 1").fetchone()
    return {"status": "ok"}


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/api/sources")
def list_sources():
    with closing(connect()) as connection:
        tables = [dict(row) for row in connection.execute("SELECT * FROM uploads ORDER BY rowid")]
        dictionaries = connection.execute("SELECT filename FROM dictionaries ORDER BY filename")
        docs = connection.execute("SELECT payload FROM documents ORDER BY filename").fetchall()
        documents = [json.loads(row["payload"]) for row in docs]
        latest = {}
        for doc in documents:
            if doc["date"]:
                latest[doc["family"]] = max(latest.get(doc["family"], ""), doc["date"])
        return (tables + [{"filename": row["filename"], "kind": "dictionary"} for row in dictionaries]
                + [{"filename": doc["filename"], "kind": "document", "date": doc["date"],
                    "version_state": ("Latest" if doc["date"] == latest.get(doc["family"]) else "Older")
                    if doc["date"] else None} for doc in documents])


@app.get("/api/chats")
def list_chats():
    with closing(connect()) as db:
        rows = db.execute(
            "WITH ids AS (SELECT chat_id AS id FROM table_turns UNION SELECT id FROM workspace_chats) "
            "SELECT ids.id, COALESCE(t.title, (SELECT prompt FROM table_turns WHERE chat_id=ids.id "
            "ORDER BY id LIMIT 1), 'New chat') AS title, "
            "(SELECT prompt FROM table_turns WHERE chat_id=ids.id ORDER BY id DESC LIMIT 1) AS last_message, "
            "COALESCE((SELECT MAX(created_at) FROM table_turns WHERE chat_id=ids.id), c.created_at) AS updated_at "
            "FROM ids LEFT JOIN workspace_chats c ON c.id=ids.id "
            "LEFT JOIN chat_titles t ON t.id=ids.id WHERE COALESCE(c.deleted,0)=0 "
            "ORDER BY updated_at DESC, ids.id"
        )
        return [{**dict(row), "title": " ".join(row["title"].split())[:100]} for row in rows]


@app.post("/api/chats", status_code=201)
def create_chat():
    chat_id = str(uuid4())
    with closing(connect()) as db, db:
        db.execute("INSERT INTO workspace_chats (id) VALUES (?)", (chat_id,))
    return {"id": chat_id}


class ChatTitle(BaseModel):
    title: str


@app.patch("/api/chats/{chat_id}")
def rename_chat(chat_id: UUID, payload: ChatTitle):
    title = " ".join(payload.title.split())
    if not 1 <= len(title) <= 100:
        raise HTTPException(422, "Enter a conversation name of 1–100 characters.")
    if not any(chat["id"] == str(chat_id) for chat in list_chats()):
        raise HTTPException(404, "Conversation not found.")
    with closing(connect()) as db, db:
        db.execute("INSERT INTO chat_titles VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET title=excluded.title",
                   (str(chat_id), title))
    return {"title": title}


@app.delete("/api/chats/{chat_id}", status_code=204)
def remove_chat(chat_id: UUID):
    with closing(connect()) as db, db:
        db.execute("INSERT INTO workspace_chats (id, deleted) VALUES (?, 1) "
                   "ON CONFLICT(id) DO UPDATE SET deleted=1", (str(chat_id),))
        db.execute("DELETE FROM table_turns WHERE chat_id=?", (str(chat_id),))
        db.execute("DELETE FROM chat_titles WHERE id=?", (str(chat_id),))
    return Response(status_code=204)


@app.delete("/api/sources", status_code=204)
def remove_source(kind: str, identifier: str):
    with closing(connect()) as db, db:
        if kind == "table":
            try:
                source_id = UUID(identifier).hex
            except ValueError as error:
                raise HTTPException(404, "Source not found.") from error
            deleted = db.execute("DELETE FROM uploads WHERE id=?", (source_id,))
            if deleted.rowcount:
                db.execute('DROP TABLE IF EXISTS "source_' + source_id + '"')
        elif kind in {"document", "dictionary"}:
            registry = "documents" if kind == "document" else "dictionaries"
            deleted = db.execute(f"DELETE FROM {registry} WHERE filename=?", (identifier,))
        else:
            raise HTTPException(404, "Source not found.")
        if not deleted.rowcount:
            raise HTTPException(404, "Source not found.")
    return Response(status_code=204)


@app.post("/api/sources", status_code=201)
def upload_source(file: UploadFile):
    filename = Path((file.filename or "").replace("\\", "/")).name
    if not filename or len(filename) > 180 or any(ord(character) < 32 for character in filename):
        raise HTTPException(422, "Provide a valid filename of at most 180 characters.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".md":
        raw = file.file.read(12001)
        if len(raw) > 12000:
            raise HTTPException(413, "Data dictionaries may be at most 12 KB.")
        try:
            body = raw.decode("utf-8-sig").strip()
        except UnicodeDecodeError as error:
            raise HTTPException(422, "Save the data dictionary as UTF-8.") from error
        if not body:
            raise HTTPException(422, "The data dictionary is empty.")
        with closing(connect()) as db, db:
            db.execute(
                "INSERT INTO dictionaries VALUES (?, ?) "
                "ON CONFLICT(filename) DO UPDATE SET body = excluded.body", (filename, body)
            )
        return {"filename": filename, "kind": "dictionary"}
    if suffix in {".pdf", ".docx", ".txt"}:
        content = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Documents may be at most 10 MB.")
        try:
            document = extract(filename, content)
        except Exception as error:
            raise HTTPException(422, "Could not extract text from this document.") from error
        with closing(connect()) as db, db:
            db.execute(
                "INSERT INTO documents VALUES (?, ?) ON CONFLICT(filename) DO UPDATE SET payload = excluded.payload",
                (filename, json.dumps(document)),
            )
        return {"filename": filename, "kind": "document", "date": document["date"]}
    if suffix != ".csv":
        raise HTTPException(415, "Choose CSV, PDF, DOCX, TXT or a Markdown data dictionary.")
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "CSV files may be at most 10 MB.")
    try:
        columns, rows = parse_csv(content)
    except UnicodeDecodeError as error:
        raise HTTPException(422, "Save the CSV as UTF-8 and try again.") from error
    except (csv.Error, ValueError) as error:
        raise HTTPException(422, str(error)) from error
    return save_csv(filename, columns, rows)

@app.get("/api/table-schema")
def table_schema():
    with closing(connect()):
        return catalog(DATABASE)


class TableQuestion(BaseModel):
    question: str = ""
    sql: str = ""
    chat_id: UUID | None = None


@app.get("/api/table-history/{chat_id}")
def table_history(chat_id: UUID):
    with closing(connect()) as db:
        turns = db.execute(
            "SELECT prompt, answer, created_at FROM table_turns WHERE chat_id = ? ORDER BY id",
            (str(chat_id),),
        )
        return [
            {"prompt": row["prompt"], "answer": json.loads(row["answer"]), "created_at": row["created_at"]}
            for row in turns
        ]


def resolved_references(question, history):
    references = {}
    for match in re.finditer(r"\b(?:that|this|the same) ([a-z]+)\b", question.casefold()):
        entity = match.group(1)
        labels = (f"{entity}_name", entity, f"{entity}_id")
        for turn in reversed(history):
            if len(turn["rows"]) != 1:
                continue
            columns = [str(column).casefold().replace(" ", "_") for column in turn["columns"]]
            name = next((column for column in labels if column in columns), None)
            if name:
                row = turn["rows"][0]
                value = row[columns.index(name)]
                if value is not None:
                    references[match.group()] = {"column": name, "value": value}
                    break
    return references


def previous_result_row(question, turns):
    """Resolve a direct request for one numbered row in the preceding SQL result."""
    match = re.fullmatch(
        r"(?:what (?:was|is) (?:[^?]+? for )?|what about |show me )the (first|second|third) (?:one|row)\??",
        question.casefold(),
    )
    if not match or not turns:
        return None
    prior = turns[-1]["answer"]
    index = ("first", "second", "third").index(match[1])
    if not prior.get("sources") or not prior.get("sql") or len(prior.get("rows", [])) <= index:
        return None
    return {
        "columns": prior["columns"], "rows": [prior["rows"][index]],
        "message": f"Row {index + 1} from the previous query result.",
        "computations": [{"sources": prior["sources"], "sql": prior["sql"]}],
    }


def first_chart_query(question, kind, turns):
    limit = re.search(r"\btop\s+(\d{1,2})\b", question, re.I)
    if not kind or not limit or not re.search(r"\bfirst question\b", question, re.I) or not turns:
        return ""
    sql = (turns[0]["answer"].get("sql") or "").strip()
    if not re.search(r"\bORDER\s+BY\b", sql, re.I):
        return ""
    return re.sub(r"\bLIMIT\s+\d+\s*;?\s*$", "LIMIT " + str(min(30, int(limit.group(1)))), sql,
                  count=1, flags=re.I) if re.search(r"\bLIMIT\s+\d+\s*;?\s*$", sql, re.I) else ""


def unknown_policy_owner(question, docs):
    match = re.match(r"\s*(?:what is|what are|what was|how long is)\s+(?!the\s)([\w][\w &.-]{1,60})['’]s\s+(.+)", question, re.I)
    if not match or not re.search(r"\b(?:policy|return window|refund|warranty|terms)\b", match.group(2), re.I):
        return False
    owner = re.sub(r"[^\w]+", " ", match.group(1).casefold()).strip()
    if not owner:
        return False
    content = " ".join(doc["filename"] + " " + " ".join(chunk["text"] for chunk in doc["chunks"]) for doc in docs)
    return owner not in re.sub(r"[^\w]+", " ", content.casefold())


def save_turn(chat_id, prompt, answer):
    with closing(connect()) as db, db:
        db.execute(
            "INSERT INTO table_turns (chat_id, prompt, answer) SELECT ?, ?, ? "
            "WHERE NOT EXISTS (SELECT 1 FROM workspace_chats WHERE id=? AND deleted=1)",
            (str(chat_id), prompt, json.dumps(answer), str(chat_id)),
        )


@app.post("/api/table-answer")
def answer_table(request: TableQuestion, http: Request, response: Response):
    return answer_question(request, http, response, lambda message: None)


@app.post("/api/table-answer/stream")
async def stream_answer(request: TableQuestion, http: Request):
    request.chat_id = request.chat_id or uuid4()
    loop = asyncio.get_running_loop()
    events = asyncio.Queue()

    def update(message):
        loop.call_soon_threadsafe(events.put_nowait, {"type": "progress", "message": message})

    async def run():
        try:
            answer = await asyncio.to_thread(answer_question, request, http, Response(), update)
            events.put_nowait({"type": "answer", "answer": answer})
        except HTTPException as error:
            events.put_nowait({"type": "error", "message": str(error.detail)})
        except Exception:
            events.put_nowait({"type": "error", "message": "The request could not be completed."})

    async def stream():
        task = asyncio.create_task(run())
        try:
            while True:
                try:
                    event = await asyncio.wait_for(events.get(), 10)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield "data: " + json.dumps(event) + "\n\n"
                if event["type"] != "progress":
                    break
        finally:
            if task.done():
                await task

    response = StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
    response.set_cookie("voltkart_chat", str(request.chat_id), httponly=True,
                        secure=bool(PUBLIC_ORIGIN), samesite="strict", max_age=31_536_000)
    return response


def answer_question(request, http, response, progress):
    chat_id = request.chat_id
    if chat_id is None:
        try:
            chat_id = UUID(http.cookies.get("voltkart_chat", ""))
        except ValueError:
            chat_id = uuid4()
    response.set_cookie("voltkart_chat", str(chat_id), httponly=True, secure=bool(PUBLIC_ORIGIN), samesite="strict", max_age=31_536_000)
    sources = table_schema()
    question = request.question.strip()
    sql = request.sql.strip()
    answer = {"columns": [], "rows": [], "sources": [], "dictionaries": [], "claims": [], "sql": ""}
    kind = chart_kind(question)
    try:
        reused_sql = first_chart_query(question, kind, table_history(chat_id)) if kind and "first question" in question.casefold() else ""
        if reused_sql:
            progress("Reusing the first answer's data scope")
            answer.update(run_select(DATABASE, reused_sql, sources))
        elif sql:
            progress("Running read-only SQL")
            answer.update(run_select(DATABASE, sql, sources))
        elif not question or len(question) > 4000:
            raise QueryError("Enter a question of up to 4,000 characters.")
        elif re.search(r"\b(?:first|second|third) (?:one|row)\??$", question.casefold()) and (
            selected_row := previous_result_row(question, table_history(chat_id))
        ):
            answer.update(selected_row)
        elif "summarize" in question.casefold() and "so far" in question.casefold():
            turns = table_history(chat_id)
            answer["message"] = ("Here is what we discussed." if turns else "No saved discussion yet.")
            answer["columns"] = ["Previous question", "Answer excerpt"] if turns else []
            for turn in turns[-20:]:
                previous = turn["answer"]
                values = [" | ".join(map(str, row)) for row in previous["rows"][:3]]
                values.extend(claim["text"] for claim in previous.get("claims", []))
                if previous.get("message"):
                    values.insert(0, previous["message"])
                answer["rows"].append([turn["prompt"], "; ".join(values) or previous.get("message", "")])
                answer["claims"].extend(previous.get("claims", []))
                if previous["sources"]:
                    answer.setdefault("computations", []).append(
                        {"sources": previous["sources"], "sql": previous["sql"]}
                    )
        else:
            progress("Reading uploaded sources")
            with closing(connect()) as db:
                dictionaries = dict(db.execute("SELECT filename, body FROM dictionaries").fetchall())
                docs = [json.loads(row[0]) for row in db.execute("SELECT payload FROM documents")]
                previous = db.execute(
                    "SELECT prompt, answer FROM table_turns WHERE chat_id = ? "
                    "AND COALESCE(json_extract(answer, '$.failed'), 0) = 0 ORDER BY id DESC LIMIT 4",
                    (str(chat_id),),
                ).fetchall()
                if re.search(r"\bfirst question\b", question, re.I):
                    first = db.execute(
                        "SELECT prompt, answer FROM table_turns WHERE chat_id=? AND "
                        "COALESCE(json_extract(answer, '$.failed'),0)=0 ORDER BY id LIMIT 1", (str(chat_id),)
                    ).fetchone()
                    if first and first not in previous:
                        previous.append(first)
            if unknown_policy_owner(question, docs):
                answer["message"] = "The uploaded sources do not cover the retailer named in this question."
                save_turn(chat_id, question, answer)
                return answer
            if sum(map(len, dictionaries.values())) > 24_000:
                raise QueryError("The combined data dictionaries exceed the query context limit.")
            history = []
            for row in reversed(previous):
                result = json.loads(row["answer"])
                history.append({
                    "question": row["prompt"][:1000],
                    "columns": result["columns"][:15],
                    "rows": [[str(value)[:200] if value is not None else None for value in values[:15]]
                             for values in result["rows"][:5]],
                    "claims": [claim["text"] for claim in result.get("claims", [])[:4]],
                })
            evidence = select_evidence(question, docs)
            if not evidence and historical_scope(question) and docs:
                answer["message"] = "No uploaded document matches the specified policy version date."
                save_turn(chat_id, question, answer)
                return answer
            if not (sources or evidence):
                raise QueryError("Upload a table or document first.")
            schema = planner_schema(DATABASE, sources)
            words = set(re.findall(r"[a-z]+", question.casefold()))
            transaction = bool(words & {"order", "transaction", "invoice", "purchase"}
                               and re.search(r"\b[A-Za-z]{1,12}[-_]?\d{2,}\b", question)
                               and words & {"eligible", "allowed", "return", "refund", "fee", "covered", "warranty"})
            closure = bool(words & {"closed", "closure", "shut"}
                           and words & {"data", "orders", "sales", "records", "transactions"})
            explicit_comparison = bool(
                words & {"document", "policy", "notice", "handbook", "terms", "guidelines"}
                and words & {"tables", "data", "records", "csv", "orders", "order", "transactions"}
            )
            require_hybrid = bool(sources and evidence and (transaction or closure or explicit_comparison))
            nested_frequency = "most common" in question.casefold() and question.casefold().count("most") > 1
            objective = ("Use two independent GROUP BY stages. First count and select the leading entity "
                         "without grouping by its secondary attribute, then rank attribute counts within that entity."
                         if nested_frequency else "")
            if closure:
                objective = ("Count activity for the particular location and notice dates, "
                             "grouped by channel and status whenever those fields exist. "
                             "A single total is insufficient to distinguish on-site activity from online activity. Count distinct transaction IDs, never item rows. Avoid joins to line items and omit monetary figures.")
            elif transaction:
                objective = ("Look up the transaction identifier verbatim and return the matching person, "
                             "membership or eligibility attributes, item category and status when present. "
                             "Use the user's provided elapsed time for the policy comparison.")
            if kind:
                objective += (" Return SQL with a categorical label first and one numeric measure second. "
                              "Use chronological order for a time series and honor the requested limit. "
                              "If referencing the first question, apply its data scope and metric.")
            references = resolved_references(question, history)
            if references:
                lookup_reference_keys(DATABASE, sources, references)
            referential = bool(re.search(
                r"\b(?:that|those|these|same|previous|earlier|first|second|third|it|they|them)\b|^\s*(?:and|what about|how about)\b",
                question.casefold(),
            ))
            if not (references or referential):
                history = []
            table_words = {piece.rstrip("s") for name in schema
                           for piece in re.findall(r"[a-z]+", name.casefold())}
            math_words = {"most", "highest", "lowest", "top", "count", "total", "sum", "average", "many"}
            schema_fields = {column.casefold() for info in schema.values() for column in info["columns"]}
            grouped_metric = bool(words & math_words and "by" in words and words & schema_fields)
            table_only = bool(sources and not require_hybrid and (
                references or grouped_metric or kind
                or (words & math_words and {word.rstrip("s") for word in words} & table_words)
            ))
            direct_excerpt = []
            if not (table_only or require_hybrid):
                direct_excerpt = (duration_excerpt(question, evidence) or reporting_excerpt(question, evidence)
                                  or explicit_exclusion(question, evidence))
            if direct_excerpt:
                answer["claims"] = direct_excerpt
                decision = {"route": "excerpt"}
            else:
                progress("Planning the answer")
                try:
                    decision = plan(question, schema, dictionaries, history, {} if table_only else evidence,
                                    require_hybrid, objective, table_only, references)
                except QueryError as error:
                    if "did not return a usable query" not in str(error):
                        raise
                    decision = plan(question, schema, dictionaries, history, {} if table_only else evidence,
                                    require_hybrid, objective + " Return a single valid JSON object only.",
                                    table_only, references)
                if require_hybrid and not decision.get("sql"):
                    decision = plan(question, schema, dictionaries, history, evidence,
                                    require_hybrid=True, sql_objective=objective + " Return the read-only evidence query before interpreting the policy.",
                                    references=references)
                if table_only and not decision.get("sql"):
                    decision = plan(question, schema, dictionaries, history, {},
                                    sql_objective="Derive the requested aggregation from the supplied tables and dictionary.",
                                    table_only=True, references=references)
            route = "hybrid" if require_hybrid and decision.get("sql") else decision.get("route")
            if table_only and decision.get("sql"):
                route = "table"
            if route in {"table", "hybrid"}:
                progress("Querying uploaded tables")
                sql = decision.get("sql")
                if not isinstance(sql, str) or not sql.strip():
                    raise QueryError("The model did not derive a query from the available sources.")
                try:
                    if references and not sql_uses_references(sql, references):
                        raise QueryError("SQL did not use the verified follow-up reference.")
                    if nested_frequency and len(re.findall(r"\bGROUP\s+BY\b", sql, re.I)) < 2:
                        raise QueryError("The query must use separate frequency aggregations.")
                    if closure and re.search(r"\bJOIN\b", sql, re.I) and not re.search(r"\bCOUNT\s*\(\s*DISTINCT\b", sql, re.I):
                        raise QueryError("Joined closure queries must count distinct transaction IDs.")
                    answer.update(run_select(DATABASE, real_literal_division(sql), sources))
                except QueryError as error:
                    if not any(issue in str(error) for issue in ("no such column:", "no such table:", "syntax error", "follow-up reference", "separate frequency aggregations", "distinct transaction IDs")):
                        raise
                    correction = (
                        objective + " Correct the previous SQL using the supplied schema. "
                        + "SQLite reported " + str(error)[:250] + ". Previous SQL: " + sql[:1800]
                    )
                    decision = plan(question, schema, dictionaries, history, {} if table_only else evidence,
                                    require_hybrid, correction, table_only, references)
                    sql = decision.get("sql")
                    if not isinstance(sql, str) or not sql.strip():
                        raise error
                    if references and not sql_uses_references(sql, references):
                        raise QueryError("I could not build a query for the verified follow-up reference.")
                    if nested_frequency and len(re.findall(r"\bGROUP\s+BY\b", sql, re.I)) < 2:
                        raise QueryError("The query must use separate frequency aggregations.")
                    if closure and re.search(r"\bJOIN\b", sql, re.I) and not re.search(r"\bCOUNT\s*\(\s*DISTINCT\b", sql, re.I):
                        raise QueryError("Joined closure queries must count distinct transaction IDs.")
                    answer.update(run_select(DATABASE, real_literal_division(sql), sources))
                answer["assumption"] = str(decision.get("assumption") or "")[:800]
                answer["dictionaries"] = list(dictionaries)
            if route == "document":
                progress("Checking dated document excerpts")
                answer["claims"] = validated_claims(decision, evidence)
            multipart = bool(re.search(r"\band\s+(?:what|is|does|who|how|would|can)\b", question.casefold()))
            if (evidence and not table_only and not require_hybrid and route not in {"table", "hybrid", "excerpt"}
                    and (not answer["claims"] or multipart)):
                families = list(dict.fromkeys(source["family"] for source in evidence.values()))[:2]
                focused = {key: source for key, source in evidence.items() if source["family"] in families}
                verified = validated_claims(explain(question, focused), focused)
                if multipart and len({(claim["filename"], claim["location"]) for claim in verified}) < 2:
                    clauses = re.split(r"\band\s+(?=(?:what|is|does|who|how|would|can)\b)", question, maxsplit=1, flags=re.I)
                    context = "Answer only this clause: " + clauses[1] + "\nOriginal question for context: " + question
                    second = validated_claims(explain(context, focused), focused)
                    verified.extend(claim for claim in second if claim not in verified)
                if verified:
                    existing = {(claim["filename"], claim["location"], claim["quote"]) for claim in verified}
                    answer["claims"] = verified + [claim for claim in answer["claims"]
                                                   if (claim["filename"], claim["location"], claim["quote"]) not in existing]
                answer["claims"] = documented_limit(question, focused, answer["claims"]) or explicit_exclusion(question, evidence)
            elif route == "hybrid" and evidence:
                progress("Comparing table data and document evidence")
                requested = decision.get("evidence_ids")
                related = {
                    evidence[str(item)]["family"] for item in requested
                    if isinstance(item, (str, int)) and str(item) in evidence
                } if isinstance(requested, list) else set()
                hybrid_evidence = {key: source for key, source in evidence.items()
                                   if not related or source["family"] in related}
                table_result = {
                    "columns": answer["columns"], "rows": answer["rows"][:15],
                    "verified_sql": answer["sql"], "tables": answer["sources"],
                }
                extracted = explain(question, hybrid_evidence, table_result)
                answer["claims"] = validated_claims(extracted, hybrid_evidence)
                conclusion = extracted.get("conclusion")
                if (not answer["claims"] or not isinstance(conclusion, str) or not conclusion.strip()) and len(hybrid_evidence) < len(evidence):
                    extracted = explain(question, evidence, table_result)
                    widened = validated_claims(extracted, evidence)
                    if widened and isinstance(extracted.get("conclusion"), str):
                        answer["claims"] = widened
                        conclusion = extracted["conclusion"]
                grounded_fee = grounded_return_fee(question, answer, evidence)
                if grounded_fee:
                    conclusion, answer["claims"] = grounded_fee
                elif multipart and answer["claims"] and (len({claim["location"] for claim in answer["claims"]}) < 2 or re.search(r"\bif\s+it\s+were\b", question, re.I)) and "waiv" not in str(conclusion).casefold():
                    clauses = re.split(r"\band\s+(?=(?:what|is|does|who|how|would|can)\b)", question, maxsplit=1, flags=re.I)
                    additional = explain("Assume the return is within the allowed period. Apply the documented waiver or fee to the customer in the verified rows. Do not evaluate the actual elapsed time. Address: " + clauses[1]
                                         + "\nOriginal question for context: " + question, evidence, table_result)
                    extra = validated_claims(additional, evidence)
                    clarification = additional.get("conclusion")
                    if extra and isinstance(clarification, str) and clarification.strip():
                        answer["claims"].extend(claim for claim in extra if claim not in answer["claims"])
                        conclusion = (conclusion or "") + " " + clarification
                if closure and answer["claims"]:
                    conclusion = recorded_in_store_activity(answer) or conclusion
                if answer["claims"] and answer["rows"] and isinstance(conclusion, str) and conclusion.strip():
                    answer["message"] = conclusion[:1500]
                else:
                    answer["message"] = "The table calculation completed, but I could not verify the document comparison."
            if not answer["rows"] and not answer["claims"]:
                answer["message"] = "I could not find enough evidence in the uploaded sources to answer."
        if kind:
            answer["chart"] = chart_from_result(kind, question, answer)
            if not answer["chart"]:
                answer["chart_notice"] = "A chart needs up to 30 results with a label and a numeric value."
        save_turn(chat_id, question or request.sql.strip(), answer)
        return answer
    except QueryError as error:
        prompt = question or request.sql.strip()
        if prompt and len(prompt) <= 16_000:
            failure = {"columns": [], "rows": [], "sources": [], "dictionaries": [],
                       "claims": [], "sql": "", "failed": True, "message": str(error)}
            save_turn(chat_id, prompt, failure)
        raise HTTPException(422, str(error), headers={"Set-Cookie": response.headers["set-cookie"]}) from error


@app.get("/api/table-history/{chat_id}/export")
def export_history(chat_id: UUID):
    turns = table_history(chat_id)
    if not turns:
        raise HTTPException(404, "There are no saved messages to export.")
    title = next((item["title"] for item in list_chats() if item["id"] == str(chat_id)), None)
    return Response(
        conversation_pdf(turns, title=title), media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="voltkart-chat.pdf"'},
    )

@app.get("/api/table-history/{chat_id}/export.xlsx")
def export_results(chat_id: UUID):
    content = result_workbook(table_history(chat_id))
    if content is None:
        raise HTTPException(404, "There are no complete SQL result tables to export.")
    return Response(
        content, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="voltkart-results.xlsx"'},
    )
