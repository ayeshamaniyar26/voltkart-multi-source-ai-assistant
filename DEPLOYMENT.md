# Deploy VoltKart for reviewer access

## Recommended setup

Use **one Render Web Service** for the browser frontend and FastAPI backend. FastAPI serves the static HTML and all API routes from the same HTTPS origin. This preserves the relative API paths, chat cookies, origin checks, and PDF downloads.

Use the existing **SQLite** design on a Render persistent disk. The database stores imported CSV rows, parsed document excerpts, dictionaries and chat turns. No vector database or raw-upload bucket is used. PostgreSQL would require replacing SQLite-specific authorization, temporary views and SQL planning. Vercel would require splitting frontend hosting and changing cross-origin requests and session behavior. Neither migration is needed for a reviewer demo.

Use a **password-protected reviewer demo** rather than an open public upload service. The browser prompts for username `reviewer` and a shared demo password. The hosted demo has one shared workspace. Upload only the provided fictional sample files or other data intended for everyone with the demo password.

## Render setup

1. In [Render Dashboard](https://dashboard.render.com/), create a **Web Service**, connect the verified GitHub repository and select the branch you intend to deploy. Use the repository root and the Python runtime.
2. Build command

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Start command

   ```bash
   python -m uvicorn app:app --host 0.0.0.0 --port "$PORT" --workers 1
   ```

4. Set the health check path to `/healthz`. Choose one paid instance, attach a persistent disk at `/var/data`, and start with 1 GB.
5. Set these environment variables in Render. Enter actual secrets in the dashboard only.

   | Name | Value |
   |---|---|
   | `VOLTKART_DATABASE` | `/var/data/sources.db` |
   | `VOLTKART_DEMO_PASSWORD` | A generated password of at least 16 characters |
   | `CHAT_MODEL_URL` | `https://api.groq.com/openai/v1/chat/completions` |
   | `CHAT_MODEL_NAME` | `openai/gpt-oss-120b` |
   | `CHAT_MODEL_KEY` | Your Groq key, or omit it when using Gemini only |
   | `GEMINI_API_KEY` | Your Gemini key, if used |
   | `GEMINI_MODEL_NAME` | `gemini-3.5-flash-lite` |
   | `VOLTKART_PUBLIC_ORIGIN` | Only needed to override Render’s default public URL for a custom HTTPS domain |

6. Deploy, open the assigned HTTPS URL, and sign in as `reviewer`. Upload the sample bundle, ask a table question and a dated-policy question, and download the PDF. Restart the service and verify the same chat and source library recover. Share the link and password separately through your reviewer channel.

Render advertises Starter compute from **USD 7/month** and persistent disk storage at **USD 0.25 per GB/month**, so a 1 GB setup starts around **USD 7.25/month** before taxes, usage charges or applicable plan changes. Confirm the total in the Render dashboard. Free web services cannot attach persistent disks, can sleep after idle time, and lose local SQLite data on restart or redeploy. Free hosted model quotas still apply. [Render pricing](https://render.com/pricing?trk=public_profile__reactions-text) · [Persistent disks](https://render.com/docs/disks) · [Free instances](https://render.com/docs/free) · [FastAPI setup](https://render.com/docs/deploy-fastapi)

## If GitHub reports “Repository not found”

Open the target in GitHub using the correct owner account. Verify the URL and confirm the authenticated account can write to it. If the repo is private, grant access to the account or GitHub connector you plan to use. Inspect its default branch and contents before pushing. If it contains unrelated files or history, integrate the prepared commits without a force push.
