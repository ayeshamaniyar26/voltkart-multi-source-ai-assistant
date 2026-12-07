# VoltKart architecture

```mermaid
flowchart LR
  UI[Browser workspace] --> API[FastAPI]
  API --> CSV[CSV ingestion and schema profiling]
  API --> Docs[Document extraction and retrieval]
  API --> Model[Model routing and planning]
  API --> Web[Optional Tavily search]
  Web --> Evidence
  Model --> SQL[Read-only SQLite execution]
  Docs --> Evidence[Validated source quotes]
  SQL --> Chart[Chart from executed result]
  Chart --> History
  SQL --> History[Persisted chat and citations]
  Evidence --> History
  History --> UI
  History --> PDF[PDF download]
  History --> Excel[Complete SQL results to XLSX]
```

## Stored data

- `uploads` maps an upload ID to the original filename and row count. Each source has its own SQL table. Unique filename stems are exposed as read-only views during calculations.
- `dictionaries` stores uploaded Markdown business definitions by filename.
- `documents` stores extracted chunks, sparse lexical vectors, document family, date, and source locations under the uploaded filename.
- `table_turns` stores the conversation ID, prompt, answer and citation JSON, and UTC creation time. A chat ID index supports history lookup.

## API

- `GET /api/sources` lists uploaded files. `POST /api/sources` accepts a multipart file.
- `GET /api/table-schema` lists table identifiers and available fields.
- `POST /api/table-answer` accepts a question or SQL and returns result rows and source evidence. The browser supplies a chat ID or uses the server cookie.
- `POST /api/table-answer/stream` streams progress and the saved answer.
- `GET /api/chats` and `POST /api/chats` list and create saved conversations. A chat or source can be deleted by ID.
- `GET /api/table-history/{chat_id}` restores saved turns.
- `GET /api/table-history/{chat_id}/export` downloads the conversation PDF. The `/export.xlsx` variant serializes complete result tables and source SQL.

This is a local, single-user app. The installed model endpoint receives the question and selected metadata, recent result excerpts, and document evidence as needed. The SQL engine has a read-only database connection, a SQLite operation allowlist, an execution deadline, and a result cap. Evidence quotes are verified against extracted text. The model still interprets which fact the quote supports and which version applies.
