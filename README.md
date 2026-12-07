# VoltKart Multi-Source Chat Assistant

Ask questions about uploaded business tables and dated documents. The workspace displays computed rows, source excerpts, and the SQL behind table answers.

VoltKart is a single-service application. Python and FastAPI serve the HTML, CSS and JavaScript interface and API. SQLite stores uploaded data and chat history. The app uses pypdf and python-docx for text extraction, ReportLab for PDF, and openpyxl for Excel. Tavily provides optional web search.

## Run locally on Windows

Clone the repository and run the following in PowerShell with Python 3.11 or newer.

~~~powershell
git clone https://github.com/ayeshamaniyar26/voltkart-multi-source-ai-assistant.git
Set-Location voltkart-multi-source-ai-assistant
~~~

FastAPI serves the browser workspace from the same process as the API.

~~~powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
~~~

Open `.env` in VS Code and add your own Groq key after `CHAT_MODEL_KEY=`. The example includes a Groq URL and model. For a compatible local model, replace the URL and model and leave the key empty if the endpoint permits it. Restart after editing the configuration.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --env-file .env
~~~

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Upload the six CSVs, the eight documents, and `DATA_DICTIONARY.md`. Use **Plain English** for a normal question or **SQL** for direct, read-only exploration. Add more files through **Source library**. Exact repeat CSV uploads reuse the existing source. Rename a different CSV that shares an existing filename.

An empty workspace has no chat export. After a turn is saved, **Download PDF** exports the conversation. When the current chat contains a complete SQL table, **Download Excel** exports those results with original values, a sheet for each query, and a **Sources and SQL** tab. Results cut off by the row limit are omitted. Uploaded data and chat turns are kept under the ignored `data/` directory.

## Architecture and tests

See [Architecture](ARCHITECTURE.md), [Project plan](PROJECT_PLAN.md), [Requirements matrix](REQUIREMENTS.md), and [Final audit](FINAL_AUDIT_REPORT.md).

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
~~~

The automated regression suite uses temporary databases and does not require a real model call. Plain-English evaluation uses the configured model and needs a valid key for hosted service.

## Current limitations

- Hosted planning shares the prompt, selected schema categories, document evidence, and recent answer excerpts with the configured model when relevant. Use a local model for data that must remain on your machine.
- SQL is run in SQLite. Model-generated filters and joins can still be wrong. Review the generated query against the supplied definitions.
- Document retrieval uses sparse lexical vectors and bounded retrieval and model comparison of dated excerpts. The app validates quotes against extracted text. Scanned PDFs require searchable text or OCR performed before upload.
- The app targets a local, single-user workspace. The hosted demo supports a shared reviewer password. Team accounts and source isolation across users are outside this workspace model. The browser supports a safe Markdown subset for headings, emphasis, lists and code. React is not required by the assignment.
- Groq's free tier can rate-limit a batch of consecutive evaluation questions. With either GPT-OSS model configured, VoltKart tries the other GPT-OSS model on HTTP 429. Each new request starts with the configured primary model. Both models use the same Groq key and can be throttled. Set CHAT_MODEL_FALLBACK to override the automatic choice, or set it to an empty value to disable switching.

## Optional Google Gemini fallback

Create a key in [Google AI Studio](https://aistudio.google.com/api-keys).
Set GEMINI_API_KEY in your ignored .env and restart the server. VoltKart
tries Gemini 3.5 Flash-Lite when both Groq models are rate-limited. To use
only Gemini, leave CHAT_MODEL_KEY empty. Gemini receives the relevant prompt
and evidence when selected. Google documents separate [free-tier pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite),
usage limits and data terms. Reviewers can configure their own keys from the
template.

## Evaluation exports

The repository includes [Chat 1](evaluation/chat1.pdf) for Q1–Q5, Q15–Q16 and Q19, [Chat 2](evaluation/chat2.pdf) for Q6–Q14 and the Q20 restart check, and [Chat 3](evaluation/chat3.pdf) for Q17. Chat 3 is partial while Q18 awaits a live Tavily key. Open each saved chat and choose **Download PDF** to reproduce the export.

## Hosted reviewer demo

See [Deployment](DEPLOYMENT.md) for the single-service Render configuration, protected workspace, persistent SQLite storage, build commands and current cost references.

## Environment

Copy the checked-in `.env.example` to `.env`. Model URL, model name, primary key and fallback settings control question planning. Supply `GEMINI_API_KEY` for the independent fallback and `TAVILY_API_KEY` for web search. The optional `VOLTKART_DATABASE` sets the SQLite path. Hosted origin and reviewer password settings are covered in [Deployment](DEPLOYMENT.md).

## Workspace tools

- Use **New chat** and the conversation list to create or switch saved chats. Deletion asks for confirmation. File uploads are shared by all chats, and removing a source leaves previously saved citations in chat history.
- Upload from the source library or drop files anywhere on the page. Questions show progress as the server plans, queries, and retrieves evidence.
- Ask for a bar, line, or pie chart based on the uploaded tables. Charts use executed SQL values and appear in the chat PDF. The result table and SQL remain available for verification.
- Set TAVILY_API_KEY to enable optional per-question web search. A checked toggle sends the question to Tavily and adds verified excerpts with their URLs. A cleared toggle performs no search. The PDF records the toggle state and sources.
- For the multiple-chat evaluation, use separate saved chats as specified in the assignment.
