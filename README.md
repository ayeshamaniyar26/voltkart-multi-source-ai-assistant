# VoltKart – Multi-Source AI Chat Assistant

## 1. Project overview

VoltKart lets a fictional electronics retailer ask questions about uploaded CSVs and dated business documents. The workspace displays results alongside the SQL or excerpts that support them.

## 2. Problem statement

Retail data spans related files and policy versions. A useful answer must join the correct records, use the effective policy, and show the evidence so a reviewer can check the result.

## 3. Objectives

Compute structured answers from uploaded rows, preserve document provenance, support follow-ups and restart recovery, and provide a reproducible local review workflow.

## 4. Core features

The workspace supports formatted chat, CSV/PDF/DOCX/TXT upload, joined table questions, dated document retrieval, citations, persisted context and PDF export. Markdown data dictionaries supply business definitions.

## 5. Bonus features

Saved conversations and bar, line and pie charts are implemented. Excel export is an additional enhancement.

## 6. Technology stack

| Layer | Implementation |
|---|---|
| Browser | HTML, CSS, JavaScript and Canvas |
| API | Python, FastAPI, Uvicorn and python-multipart |
| Data and retrieval | SQLite, pypdf, python-docx and sparse lexical ranking |
| Models | OpenAI-compatible chat endpoint, Groq fallback, optional Gemini |
| Downloads | ReportLab and openpyxl |
| Testing | pytest, FastAPI TestClient and Edge browser checks |

## 7. Architecture

```mermaid
flowchart LR
    UI[Browser workspace] --> API[FastAPI]
    API --> Intake[CSV and document ingestion]
    Intake --> DB[(SQLite)]
    API --> Plan[Question routing and model planning]
    DB --> Plan
    Plan --> SQL[Read-only SQL and chart data]
    Plan --> Docs[Dated document excerpts]
    SQL --> Answer[Answer and citations]
    Docs --> Answer
    Answer --> DB
    Answer --> UI
    DB --> Downloads[PDF and Excel downloads]
```

See [Architecture](ARCHITECTURE.md) for the storage and API details.

## 8. Repository structure

```text
index.html               Browser workspace
app.py                   FastAPI routes, storage and orchestration
table_engine.py          Schema profiling, model calls and read-only SQL
document_engine.py       Text extraction, retrieval and citation validation
workspace_features.py    Chart preparation
chat_export.py           PDF export
excel_export.py          Excel export
tests/                   Regression suite
evaluation/              Actual evaluation chat exports
docs/                    Project report in PDF and DOCX
.env.example             Configuration template
requirements.txt         Runtime dependencies
requirements-dev.txt     Test dependencies
```

FastAPI serves the frontend directly, so one server handles both layers.

## 9. Frontend

`index.html` contains chat history, source management, question entry, Markdown rendering, tables, charts, downloads and dialogs. The layout adapts from three panels on desktop to a collapsible history sidebar and stacked panels on narrow screens.

## 10. Backend

`app.py` validates uploads, handles chat and source operations, streams progress, runs analysis, stores turns and serves downloads. Same-origin checks protect the local single-workspace operations.

## 11. AI and model integration

`table_engine.py` uses the configured OpenAI-compatible chat endpoint for planning. The example config targets Groq. A rate-limited Groq model can fall back to another configured model and then to Gemini when a Gemini key is supplied. Direct SQL mode works without a model provider.

## 12. Document retrieval

`document_engine.py` extracts text with page or section locators and ranks passages by sparse lexical term frequency and inverse document frequency. It supplies bounded evidence to the answer pipeline and validates source quotes against extracted text.

## 13. Document versioning

Document dates come from an explicit date label or a date in the filename. Filename stems group revisions. The retrieval and answer logic use the latest applicable evidence, retain older-only facts with their original citations, and can filter an explicitly requested historical date.

## 14. CSV uploads and joins

Use the source library or drag and drop CSVs. The planner receives the uploaded schemas, observed categories and any Markdown business definitions. SQLite executes selections, joins and aggregates. The SQL connection is read-only and has a result cap and deadline.

## 15. Citations

Document facts list filename, date, page or section, and a supporting quote. Table facts expose the executed SQL and source filenames under **Sources and SQL**. When evidence is unavailable the app can abstain.

## 16. Conversation memory

The backend saves each question and answer in SQLite. Follow-up planning uses the current chat history and can resolve references to previous results. A fresh backend process can reopen the conversation from the same database.

## 17. Multiple chats

Create, rename, search, reopen or remove conversations through **Chats**. Chat history is scoped to a chat UUID. Uploaded sources are shared across chats in the same workspace.

## 18. PDF export

**Download PDF** exports the active conversation with ordered messages, timestamps, citations, SQL, and charts. See `chat_export.py`.

## 19. Excel export

**Download Excel** appears when the active chat contains a complete SQL result. Each qualifying result gets a worksheet. **Sources and SQL** records provenance and computation. The workbook preserves numeric types, keeps text literal and omits results truncated by the row cap. See `excel_export.py`.

## 20. Assignment bonus scope

**Web Search: Not implemented.** The original optional Q17 and Q18 are not applicable.

## 21. Charts

Ask for a bar, line or pie chart. The chart uses rows from executed SQL. The title, relevant axis labels, underlying values and query citation support review. Charts also appear in the PDF.

## 22. API endpoints

| Method | Route | Purpose |
|---|---|---|
| GET | `/`, `/healthz` | Workspace and process health |
| GET | `/api/sources`, `/api/table-schema` | Source list and schemas |
| POST, DELETE | `/api/sources` | Upload or remove a source |
| GET, POST | `/api/chats` | List or create chats |
| PATCH, DELETE | `/api/chats/{chat_id}` | Rename or remove a chat |
| POST | `/api/table-answer`, `/api/table-answer/stream` | Run a question or SQL, with optional streamed progress |
| GET | `/api/table-history/{chat_id}` | Restore saved turns |
| GET | `/api/table-history/{chat_id}/export` | Download chat PDF |
| GET | `/api/table-history/{chat_id}/export.xlsx` | Download complete SQL results |

Open [local API docs](http://127.0.0.1:8000/docs) after starting the app.

## 23. Storage

The default database is `data/sources.db`. SQLite stores uploaded table rows, `uploads` metadata, `dictionaries`, extracted `documents`, saved `workspace_chats`, `chat_titles` and `table_turns`. Local data and credentials are ignored by Git.

## 24. Installation

In Windows PowerShell with Python 3.11 or newer:

```powershell
git clone https://github.com/ayeshamaniyar26/voltkart-multi-source-ai-assistant.git
Set-Location voltkart-multi-source-ai-assistant
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

## 25. Environment configuration

| Setting | Use |
|---|---|
| `CHAT_MODEL_URL`, `CHAT_MODEL_NAME`, `CHAT_MODEL_KEY` | Primary endpoint, model and authentication |
| `CHAT_MODEL_FALLBACK` | Override the alternate Groq model |
| `GEMINI_API_KEY`, `GEMINI_MODEL_NAME` | Independent optional fallback |
| `VOLTKART_DATABASE` | Override the SQLite database path |

Keep secrets in the ignored local `.env`. Restart Uvicorn after changing configuration.

## 26. Running locally

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --env-file .env
```

Open [VoltKart](http://127.0.0.1:8000). There is one process for frontend and backend and no frontend dependency install. Extract the separately supplied assignment bundle. Upload all six CSVs, including `order_items.csv`, the eight dated documents and `DATA_DICTIONARY.md`. Wait for the source library to list 15 files. The source bundle is supplied with the assignment. Ask a question in **Plain English** or run a read-only query in **SQL** mode.

## 27. Testing

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The suite uses isolated databases and controlled model responses. Live evaluation also used the configured model, independent CSV arithmetic, original document passages and an actual backend restart.

## 28. Evaluation workflow

Use the [file upload guide](docs/FILE_UPLOAD_TESTING_GUIDE.md) to select the sample files and the [manual testing guide](docs/MANUAL_TESTING_GUIDE.md) for copy-ready prompts and expected answers. The [interview guide](docs/INTERVIEW_TESTING_GUIDE.md) covers the demonstration. The [evaluation folder](evaluation/) contains the table and policy transcripts and a [Chat 3 isolation demo](evaluation/chat3.pdf). Q17 and Q18 are not applicable in the current build. See the [final verification report](docs/FINAL_VERIFICATION_REPORT.md) for the current rerun and PDF cross-check.

## 29. Local storage and restart

Uvicorn creates the SQLite metadata tables automatically. Upload the original sample files to populate the database. Keep using the same database path across restarts. A fresh clone starts with an empty source library.

## 30. Limitations

Model planning can choose an incorrect join or misinterpret a policy, so review its displayed evidence. Scanned PDFs require prior OCR. Lexical ranking can miss paraphrases. Configured model calls receive relevant question context. The app supports one trusted workspace and model quotas can interrupt live evaluation.

## 31. Conclusion

VoltKart pairs reproducible SQL and dated evidence with persistent chat and reviewable exports. See the [requirements matrix](REQUIREMENTS.md), [project report](docs/PROJECT_REPORT.pdf) and [verification report](docs/FINAL_VERIFICATION_REPORT.md) for verification and remaining submission steps.
