import io
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

import app
from document_engine import extract, validated_claims
from table_engine import catalog, planner_schema


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATABASE", tmp_path / "test.db")
    with TestClient(app.app) as api:
        yield api


def upload(client, name, content):
    return client.post("/api/sources", files={"file": (name, content)})


def test_unseen_join_context_and_pdf(client):
    assert upload(client, "catalog.csv", b"item,category\nA,Cameras\nB,Tripods\n").status_code == 201
    assert upload(client, "ledger.csv", b"line,item,units\n1,A,4\n2,A,3\n3,B,2\n").status_code == 201
    schema = planner_schema(app.DATABASE, catalog(app.DATABASE))
    assert "Cameras" in schema["catalog"]["observed_categories"]["category"]
    query = (
        "SELECT category, SUM(CAST(units AS INTEGER)) AS units "
        "FROM catalog JOIN ledger USING (item) GROUP BY category ORDER BY units DESC"
    )
    chat = str(uuid4())
    result = client.post("/api/table-answer", json={"sql": query, "chat_id": chat})
    assert result.status_code == 200
    assert result.json()["rows"] == [["Cameras", 7], ["Tripods", 2]]
    assert result.json()["sources"] == ["catalog.csv", "ledger.csv"]
    assert client.get(f"/api/table-history/{chat}").json()[0]["answer"]["sql"] == query
    pdf = client.get(f"/api/table-history/{chat}/export")
    assert pdf.status_code == 200
    extracted = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf.content)).pages)
    assert "catalog.csv" in extracted
    assert "Cameras" in extracted
    assert "2 result rows" in extracted


def test_same_upload_is_idempotent(client):
    first = upload(client, "items.csv", b"id,price\nA,10\n")
    again = upload(client, "items.csv", b"id,price\nA,10\n")
    different = upload(client, "items.csv", b"id,price\nA,11\n")
    assert first.json() == again.json()
    assert different.status_code == 409
    assert len(client.get("/api/sources").json()) == 1


@pytest.mark.parametrize("filename,body,status", [
    ("bad.csv", b"id,name\n1\n", 422),
    ("empty.csv", b"", 422),
    ("bad.pdf", b"bad PDF", 422),
    ("bad.docx", b"bad docx", 422),
    ("bad.exe", b"unused", 415),
])
def test_invalid_upload(client, filename, body, status):
    assert upload(client, filename, body).status_code == status


def test_sql_requires_uploaded_tables_and_permits_ranking(client):
    assert upload(client, "items.csv", b"id\nA\nB\n").status_code == 201
    response = client.post("/api/table-answer", json={
        "sql": "SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS position FROM items"
    })
    assert response.json()["rows"] == [["A", 1], ["B", 2]]
    for statement in ("SELECT * FROM uploads", "DELETE FROM items", "SELECT * FROM sqlite_master"):
        response = client.post("/api/table-answer", json={"sql": statement})
        assert response.status_code == 422


def test_document_citation_requires_matching_evidence(client):
    raw = b"Dispatch handbook\nDocument Date: 2025-07-01\nClaims must be filed within three days."
    assert upload(client, "dispatch.txt", raw).status_code == 201
    document = extract("dispatch.txt", raw)
    assert document["date"] == "2025-07-01"
    source = {"filename": document["filename"], "date": document["date"], **document["chunks"][0]}
    evidence = {"1": source}
    response = {"claims": [
        {"text": "Three days.", "source": "1", "quote": "Claims must be filed within three days."},
        {"text": "Seven days.", "source": "1", "quote": "Claims must be filed within seven days."},
        {"text": "Unknown source.", "source": "99", "quote": "Claims must be filed within three days."},
    ]}
    claims = validated_claims(response, evidence)
    assert len(claims) == 1
    assert claims[0]["date"] == "2025-07-01"


def test_cross_origin_upload_rejected(client):
    blocked = client.post(
        "/api/sources", headers={"Origin": "https://other.example"},
        files={"file": ("items.csv", b"id\nA\n")},
    )
    assert blocked.status_code == 403
    assert client.get("/api/sources").json() == []


def test_names_aggregation(client):
    assert upload(client, "people.csv", b"id,name\nA,One\nB,Two\n").status_code == 201
    response = client.post("/api/table-answer", json={
        "sql": "SELECT COUNT(*), GROUP_CONCAT(name, ', ') FROM people"
    })
    assert response.json()["rows"] == [[2, "One, Two"]]



def test_money_precision_does_not_round_general_measurements(client):
    assert upload(client, "usage.csv", b"id,value\nA,0.1\nB,0.2\n").status_code == 201
    query = "SELECT SUM(CAST(value AS REAL)) AS spend, 1.23456 AS ratio FROM usage"
    result = client.post("/api/table-answer", json={"sql": query}).json()
    assert result["rows"] == [[0.30, 1.23456]]



def test_followup_reference_uses_verified_key(client):
    from table_engine import lookup_reference_keys, sql_uses_references

    assert upload(client, "sites.csv", b"site_id,site_name\nA,North Hub\nB,South Hub\n").status_code == 201
    references = app.resolved_references(
        "How many shipments arrived at that site?",
        [{"columns": ["site_name"], "rows": [["North Hub"]]}],
    )
    lookup_reference_keys(app.DATABASE, catalog(app.DATABASE), references)
    assert references["that site"]["key_value"] == "A"
    assert sql_uses_references("SELECT * FROM sites WHERE site_id = 'A'", references)
    assert not sql_uses_references("SELECT * FROM sites WHERE site_id = 'B'", references)



def test_untrusted_host_is_rejected(client):
    response = client.get("/api/sources", headers={"Host": "external.example"})
    assert response.status_code == 400


def test_deadline_excerpt_prefers_latest_matching_dated_fact(client):
    assert upload(client, "Dispatch_Guide_2024-01-01.txt", b"Dispatch guide\nInspection claims must be submitted within 9 days.").status_code == 201
    assert upload(client, "Dispatch_Guide_2025-01-01.txt", b"Dispatch guide\nInspection claims must be submitted within 3 days.").status_code == 201
    result = client.post("/api/table-answer", json={"question": "What is the inspection claims deadline?"})
    assert result.status_code == 200
    claim, = result.json()["claims"]
    assert claim["date"] == "2025-01-01"
    assert "3 days" in claim["quote"]

@pytest.mark.parametrize("primary,alternate", [
    ("openai/gpt-oss-120b", "openai/gpt-oss-20b"),
    ("openai/gpt-oss-20b", "openai/gpt-oss-120b"),
])
def test_model_fallback_after_rate_limit(monkeypatch, primary, alternate):
    import json
    from urllib.error import HTTPError

    import table_engine

    monkeypatch.setenv("CHAT_MODEL_URL", "https://api.groq.com/openai/v1/chat/completions")
    monkeypatch.setenv("CHAT_MODEL_NAME", primary)
    monkeypatch.delenv("CHAT_MODEL_FALLBACK", raising=False)
    calls = []

    def fake_open(request, timeout):
        calls.append(json.loads(request.data)["model"])
        if len(calls) == 1:
            raise HTTPError(request.full_url, 429, "Rate limited", {"Retry-After": "420"}, None)
        return io.BytesIO(b'{"choices":[{"message":{"content":"{}"}}]}')

    monkeypatch.setattr(table_engine, "urlopen", fake_open)
    assert table_engine.model_json("Reply as JSON.", {}) == {}
    assert table_engine.model_json("Reply as JSON.", {}) == {}
    assert calls == [primary, alternate, primary]


def test_both_models_rate_limited_stop(monkeypatch):
    import json
    from urllib.error import HTTPError

    import table_engine

    monkeypatch.setenv("CHAT_MODEL_URL", "https://api.groq.com/openai/v1/chat/completions")
    monkeypatch.setenv("CHAT_MODEL_NAME", "openai/gpt-oss-120b")
    monkeypatch.delenv("CHAT_MODEL_FALLBACK", raising=False)
    calls = []

    def fake_open(request, timeout):
        calls.append(json.loads(request.data)["model"])
        raise HTTPError(request.full_url, 429, "Rate limited",
                        {"Retry-After": "420" if len(calls) == 1 else "120"}, None)

    monkeypatch.setattr(table_engine, "urlopen", fake_open)
    with pytest.raises(table_engine.ModelRateLimit, match="Both configured models.*2 minute"):
        table_engine.model_json("Reply as JSON.", {})
    assert calls == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]



@pytest.mark.parametrize("use_groq", [True, False])
def test_independent_gemini_provider_uses_its_own_key(monkeypatch, use_groq):
    import json
    from urllib.error import HTTPError

    import table_engine

    monkeypatch.setenv("CHAT_MODEL_URL", "https://api.groq.com/openai/v1/chat/completions")
    monkeypatch.setenv("CHAT_MODEL_NAME", "openai/gpt-oss-120b")
    monkeypatch.setenv("CHAT_MODEL_KEY", "test-groq" if use_groq else "")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini")
    monkeypatch.delenv("GEMINI_MODEL_NAME", raising=False)
    monkeypatch.delenv("CHAT_MODEL_FALLBACK", raising=False)
    calls = []

    def fake_open(request, timeout):
        model = json.loads(request.data)["model"]
        calls.append((model, request.get_header("Authorization")))
        if model.startswith("openai/"):
            raise HTTPError(request.full_url, 429, "Rate limited", {"Retry-After": "1140"}, None)
        assert request.full_url == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        return io.BytesIO(b'{"choices":[{"message":{"content":"{}"}}]}')

    monkeypatch.setattr(table_engine, "urlopen", fake_open)
    assert table_engine.model_json("Reply as JSON.", {"question": "Test"}) == {}
    expected = [("openai/gpt-oss-120b", "Bearer test-groq"), ("openai/gpt-oss-20b", "Bearer test-groq")] if use_groq else []
    assert calls == expected + [("gemini-3.5-flash-lite", "Bearer test-gemini")]



def test_hosted_demo_requires_auth_and_preserves_same_origin(client, monkeypatch):
    monkeypatch.setattr(app, "PUBLIC_ORIGIN", "https://voltkart.example")
    monkeypatch.setattr(app, "DEMO_PASSWORD", "review-only-example")
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/").status_code == 401
    assert client.get("/api/sources", auth=("reviewer", "incorrect")).status_code == 401
    credentials = ("reviewer", "review-only-example")
    assert client.get("/api/sources", auth=credentials).status_code == 200
    response = client.post("/api/sources", auth=credentials,
                           headers={"Origin": "https://voltkart.example"},
                           files={"file": ("demo.csv", b"id\nA\n")})
    assert response.status_code == 201
    response = client.post("/api/sources", auth=credentials,
                           headers={"Origin": "https://outside.example"},
                           files={"file": ("outside.csv", b"id\nA\n")})
    assert response.status_code == 403




def test_generated_percent_division_preserves_cents(client):
    from table_engine import real_literal_division

    assert upload(client, "sales.csv", b"price, discount\n200,25\n").status_code == 201
    sql = """SELECT price * (1 - " discount" / 100) AS revenue, '/ 100' AS note FROM sales"""
    query = real_literal_division(sql)
    assert '/ 100.0' in query and "'/ 100'" in query
    result = client.post("/api/table-answer", json={"sql": query})
    assert result.json()["rows"] == [[150, "/ 100"]]



def test_labeled_window_is_selected_from_latest_applicable_section(client):
    old = b"Dispatch policy\n\nExchange Window\n---------------\n- Blue members: 12 days\n- Green members: 6 days\n"
    new = b"Dispatch policy\n\nExchange Window\n---------------\n- Blue members: 20 days\n- Green members: 8 days\n"
    assert upload(client, "dispatch_policy_2024-01-01.txt", old).status_code == 201
    assert upload(client, "dispatch_policy_2025-01-01.txt", new).status_code == 201
    result = client.post("/api/table-answer", json={"question": "What is the exchange window for Blue members?"})
    assert result.status_code == 200
    claim, = result.json()["claims"]
    assert "20 days" in claim["text"] and claim["date"] == "2025-01-01"


def test_explicit_older_limit_replaces_unsupported_unlimited_claim():
    from document_engine import documented_limit

    price = {"filename": "current.txt", "location": "Price", "text": "10%", "date": "2026-02-01"}
    unlimited = {**price, "location": "Claims", "text": "There is no limit."}
    evidence = {
        "1": {**price, "family": "plan"},
        "2": {**unlimited, "family": "plan", "text": "Submit claims online."},
        "3": {"filename": "older.txt", "family": "plan", "date": "2024-07-01",
              "location": "Claims", "text": "A maximum of 2 claims per product per year is allowed."},
    }
    result = documented_limit("What does it cost and is there a limit on claims?", evidence, [price, unlimited])
    assert result[0] == price
    assert result[1]["filename"] == "older.txt"
    assert "2 claims per product per year" in result[1]["quote"]


def test_workspace_chats_stream_and_removal(client):
    import json

    first = client.post("/api/chats").json()["id"]
    second = client.post("/api/chats").json()["id"]
    file = upload(client, "demo.csv", b"id,value\nA,7\n")
    assert file.status_code == 201
    with client.stream("POST", "/api/table-answer/stream", json={
        "chat_id": first, "sql": "SELECT id,CAST(value AS INTEGER) FROM demo"
    }) as response:
        events = [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]
    assert events[0]["type"] == "progress"
    assert events[-1]["answer"]["rows"] == [["A", 7]]
    assert client.get(f"/api/table-history/{second}").json() == []
    assert {entry["id"] for entry in client.get("/api/chats").json()} == {first, second}
    assert client.delete("/api/sources", params={"kind": "table", "identifier": file.json()["id"]}).status_code == 204
    assert client.get("/api/table-schema").json() == {}
    assert client.get(f"/api/table-history/{first}/export").status_code == 200
    assert client.delete(f"/api/chats/{first}").status_code == 204
    assert client.get(f"/api/table-history/{first}").json() == []
    assert {entry["id"] for entry in client.get("/api/chats").json()} == {second}


@pytest.mark.parametrize("kind", ["bar", "line", "pie"])
def test_charts_use_query_rows_and_render_in_pdf(kind):
    from chat_export import conversation_pdf
    from workspace_features import chart_from_result

    answer = {"rows": [["North", 7], ["South", 4]], "columns": ["region", "amount"],
              "sql": "SELECT region, amount FROM ledger", "sources": ["ledger.csv"]}
    answer["chart"] = chart_from_result(kind, "Regional totals", answer)
    assert answer["chart"]["points"] == [["North", 7], ["South", 4]]
    pdf = conversation_pdf([{"prompt": "Show totals", "answer": answer, "created_at": "2026-12-07"}])
    text = "".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages)
    assert "Regional totals" in text and "ledger.csv" in text


def test_first_chart_preserves_the_original_year():
    turns = [{"answer": {"sql": "SELECT store_name, SUM(value) FROM sites WHERE year='2025' GROUP BY store_name ORDER BY SUM(value) DESC LIMIT 1;"}}]
    sql = app.first_chart_query("Show the result of my first question as a bar chart of the top 5 stores.", "bar", turns)
    assert "WHERE year='2025'" in sql
    assert sql.endswith("LIMIT 5")


def test_external_policy_question_does_not_relabel_local_policy(client, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("No search or model call should be necessary for an out-of-scope retailer")
    monkeypatch.setattr(app, "plan", unexpected)
    document = b"North Shop Return Policy\n\nReturn Window\n-------------\nSmartphones: 7 days"
    assert upload(client, "North_Shop_Return_Policy_2026-01-01.txt", document).status_code == 201
    result = client.post("/api/table-answer", json={"question": "What is Other Shop's smartphone return window?"})
    assert result.status_code == 200
    assert not result.json()["claims"]
    assert "do not cover" in result.json()["message"]


def test_historical_match_and_new_upload_vector_are_persisted(client):
    import json
    from contextlib import closing

    for name, days in [("2025-01-15", 12), ("2025-09-01", 25)]:
        body = f"Return policy\n\nReturn Window\n-------------\n- Blue members: {days} days".encode()
        assert upload(client, f"Return_Policy_{name}.txt", body).status_code == 201
    result = client.post("/api/table-answer", json={"question":"What was the return window for Blue members in the January 2025 policy?"})
    assert result.json()["claims"][0]["date"] == "2025-01-15"
    assert "12 days" in result.json()["claims"][0]["quote"]
    with closing(app.connect()) as conn:
        payload = json.loads(conn.execute("SELECT payload FROM documents LIMIT 1").fetchone()[0])
    assert all(chunk["vector"] for chunk in payload["chunks"])


def test_excel_export_preserves_values_provenance_and_chat_scope(client):
    from openpyxl import load_workbook

    assert upload(client, "stock.csv", b"item,quantity\n=1+1,7\nCamera,4\n").status_code == 201
    chat = str(uuid4())
    other = str(uuid4())
    url = f"/api/table-history/{chat}/export.xlsx"
    assert client.get(url).status_code == 404
    queries = [
        "SELECT item, CAST(quantity AS INTEGER) AS quantity FROM stock ORDER BY quantity DESC",
        "SELECT SUM(CAST(quantity AS INTEGER)) AS total FROM stock",
    ]
    for query in queries:
        assert client.post("/api/table-answer", json={"sql": query, "chat_id": chat}).status_code == 200
    app.save_turn(other, "Private result", {"sql": "SELECT 1", "columns": ["private"], "rows": [[1]]})
    app.save_turn(chat, "Truncated result", {"sql": "SELECT 1", "columns": ["incomplete"],
                                           "rows": [[1]], "truncated": True})
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["content-type"].endswith("spreadsheetml.sheet")
    book = load_workbook(io.BytesIO(response.content))
    provenance, detail, total = book.worksheets
    assert len(book.sheetnames) == 3
    assert list(detail.values) == [("item", "quantity"), ("=1+1", 7), ("Camera", 4)]
    assert detail["A2"].data_type == "s"
    assert list(total.values) == [("total",), (11,)]
    assert [row[-1] for row in list(provenance.values)[1:]] == queries
    assert provenance["D2"].value == "stock.csv"
    assert detail.freeze_panes == "A2"

def test_older_only_reporting_field_keeps_its_document_date(client):
    assert upload(client, "Field_Supervisor_2025-01-01.txt",
                  b"Field Supervisor\n---\nReports to: Operations Lead\n").status_code == 201
    assert upload(client, "Field_Supervisor_2025-02-01.txt",
                  b"Field Supervisor\n---\nWorks from the depot.\n").status_code == 201
    answer = client.post("/api/table-answer", json={"question": "Who does the Field Supervisor report to?"})
    assert answer.status_code == 200
    assert answer.json()["claims"] == [{
        "text": "Reports to: Operations Lead", "quote": "Reports to: Operations Lead",
        "filename": "Field_Supervisor_2025-01-01.txt", "date": "2025-01-01", "location": "Field Supervisor",
    }]


def test_missing_csv_message_and_upload_recovery(client):
    assert upload(client, "ledger.csv", b"amount\n9\n").status_code == 201
    query = {"sql": "SELECT SUM(amount) FROM detail_rows"}
    missing = client.post("/api/table-answer", json=query)
    assert missing.status_code == 422
    assert "no such table: detail_rows" in missing.json()["detail"]
    assert "Available CSV names: ledger" in missing.json()["detail"]
    assert upload(client, "detail_rows.csv", b"amount\n7\n4\n").status_code == 201
    assert client.post("/api/table-answer", json=query).json()["rows"] == [[11]]

def test_chat_title_is_visible_in_list_and_pdf(client):
    chat = client.post("/api/chats").json()["id"]
    endpoint = f"/api/chats/{chat}"
    assert client.patch(endpoint, json={"title": "External"}, headers={"Origin": "https://example.org"}).status_code == 403
    assert client.patch(endpoint, json={"title": "  Demo  tables  "}).json() == {"title": "Demo tables"}
    assert client.get("/api/chats").json()[0]["title"] == "Demo tables"
    app.save_turn(chat, "First question", {"rows": [], "columns": [], "message": "Test answer"})
    pdf = client.get(f"/api/table-history/{chat}/export")
    assert "Demo tables" in PdfReader(io.BytesIO(pdf.content)).pages[0].extract_text()


def test_category_window_is_used_even_when_model_cites_only_fee():
    from workspace_features import grounded_return_fee

    answer = {"columns": ["category", "loyalty_tier"],
              "rows": [["Tablets", "Premier"], ["Audio", "Premier"]],
              "claims": [{"quote": "The restocking fee is waived for Premier members."}]}
    source = {"filename": "Policy.txt", "family": "policy", "date": "2026-01-01"}
    evidence = {
        "1": {**source, "text": "Tablets may be returned within 5 days of delivery for all tiers.",
              "location": "Return Window"},
        "2": {**source, "text": "The restocking fee is waived for Premier members.",
              "location": "Restocking Fee"},
    }
    conclusion, claims = grounded_return_fee(
        "Return the tablet 12 days after delivery. Would a fee apply if it were within the window?",
        answer, evidence,
    )
    assert "outside the 5-day window" in conclusion and "waived" in conclusion
    assert [claim["location"] for claim in claims] == ["Return Window", "Restocking Fee"]

def test_ordinal_followup_reuses_actual_previous_sql_row(client, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("A direct ordinal lookup must use the saved result")
    monkeypatch.setattr(app, "plan", unexpected)
    assert upload(client, "work_items.csv", b"state\nCompleted\nCompleted\nDeferred\n").status_code == 201
    query = "SELECT state, COUNT(*) AS total FROM work_items GROUP BY state ORDER BY total DESC"
    chat = str(uuid4())
    assert client.post("/api/table-answer", json={"chat_id": chat, "sql": query}).status_code == 200
    result = client.post("/api/table-answer", json={
        "chat_id": chat, "question": "What was the state and count for the second one?",
    })
    assert result.status_code == 200
    assert result.json()["rows"] == [["Deferred", 1]]
    assert result.json()["computations"] == [{"sql": query, "sources": ["work_items.csv"]}]
