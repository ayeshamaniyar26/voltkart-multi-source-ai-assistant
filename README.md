# VoltKart Multi-Source Chat Assistant

Ask questions about uploaded business tables and dated documents. The workspace displays computed rows, source excerpts, and the SQL behind table answers.

## Run locally on Windows

From the project directory in PowerShell, using Python 3.11 or newer:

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

An empty workspace has no chat export. After a turn is saved, **Download PDF** exports the conversation. Uploaded data and chat turns are kept under the ignored `data/` directory.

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
- Document retrieval uses bounded lexical matching and model comparison of dated excerpts. The app validates quotes against extracted text. Scanned PDFs require searchable text or OCR performed before upload.
- The app targets a local, single-user workspace. It has no team authentication or deployment configuration. Charts, web search, and the multi-chat UI are pending. The browser supports a safe Markdown subset for headings, emphasis, lists and code. React is not required by the assignment.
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

Use the exact prompts from the brief. Run Q1–Q14 in one conversation, restart the backend, then use the same chat for Q20. Download the verified conversation as evaluation/chat1.pdf. The single-chat rule applies. Chat2 and Chat3 are not required for this implementation.

## Hosted reviewer demo

See [Deployment](DEPLOYMENT.md) for the single-service Render configuration, protected workspace, persistent SQLite storage, build commands and current cost references.
