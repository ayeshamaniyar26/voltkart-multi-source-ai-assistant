# VoltKart final audit

## 7 December verification

The live evaluation uploaded all 15 sample sources into a clean workspace and ran 19 prompts through the FastAPI application with the configured model providers. All 19 matched their evaluation checks. The checks used independent CSV calculations and dated source passages. Q20 ran after terminating and restarting Uvicorn against the same SQLite database.

| Export | Verified in this run | Status |
|---|---|---|
| [chat1.pdf](evaluation/chat1.pdf) | Q1–Q5, Q15–Q16 and Q19 | 8 passed |
| [chat2.pdf](evaluation/chat2.pdf) | Q6–Q14 and Q20 | 10 passed |
| [chat3.pdf](evaluation/chat3.pdf) | Q17 | 1 passed. Q18 requires a live Tavily key. |

The final suite passed 33 tests. Edge exercised the responsive layout, drag-and-drop upload, actual chart values, saved chat switching and deletion, source deletion, and PDF download. A regression caused Q9 to abstain intermittently. The final run recovered the cited exclusion from the January 2025 policy. An unseen shipment dataset and policy fixtures provided additional generalization coverage.

## Earlier audit record

The entries below reflect the earlier single-chat build. The 7 December results supersede its feature and export statuses.

**Ayesha Maniyar · 5 December 2026**

## Submission verdict

The app runs locally, and the required questions have returned correct, independently checked answers across multiple runs. The submission still needs a complete, reviewed chat export and the explainer video. The recovered chat has conflicting and retried answers, and the initial full browser evaluation was throttled. The project report describes these limitations.

The source of truth is the eight-page **ML Intern Take-Home Assignment Multi-Source Chat Assistant** brief. It allows any frontend, requires FastAPI, prefers LangChain or LangGraph without making either mandatory, and calls for one export when the multi-chat feature is absent. Page 5 explicitly directs a single `evaluation/chat1.pdf` in that case. No placeholder or duplicate chat2/chat3 is appropriate for this implementation.

## Requirement checklist

**Totals for the ten functional requirements** · 4 PASS, 3 PARTIAL, 3 FAIL (all optional), 0 NOT TESTED. A PASS is based on observed testing of the implemented workflow. The totals do not include submission tasks in the separate checklist.

| # | Expected behavior | Implementation and source | Test and actual result | Issue and required improvement | Status |
|---|---|---|---|---|---|
| 1 | Web chat with formatted text, tables and code | `index.html` has a composer, loading/error states, result tables, SQL, and a bounded Markdown formatter | Edge verified headings, lists, emphasis, fenced code and inert raw HTML. Browser runs displayed answers and expandable evidence | Broader Markdown syntax remains outside the implemented subset | PASS |
| 2 | Upload/list CSV, PDF, DOCX and TXT and add later | `app.py` validates uploads and lists sources, `document_engine.py` extracts text | All 15 files accepted. Invalid CSV/PDF/DOCX, unsupported type, empty and oversized input were checked. Browser accepted a mixed CSV/TXT selection | Scanned PDFs require searchable text or prior OCR. Concurrent duplicate uploads were not separately load-tested | PASS |
| 3 | Calculate exact answers over joined tables dynamically | `table_engine.py` profiles uploaded schemas and executes read-only SQLite; `app.py` routes and repairs certain generated SQL errors | Q1–Q5 matched independent decimal calculations in targeted runs. An unseen two-CSV join matched 11 and 4 crates. A later recovered Q1 answer showed a wrong total | The planner can still choose a wrong aggregation. Verify every final result against the data dictionary and inspect the SQL | PARTIAL |
| 4 | Resolve dated documents by fact and cite older-only information | `document_engine.py` extracts/lists family, date and location. The router uses lexical retrieval, date-aware synthesis and an extractive duration path | Q6–Q12 were independently confirmed. Unseen versions selected three days over nine, and an older-only radio channel retained its citation | Earlier full runs lost some document answers. General version interpretation still depends partly on retrieval and the model | PARTIAL |
| 5 | Cite each claim with source and locator, or report missing evidence | `document_engine.py` validates source excerpts, `table_engine.py` tracks tables and SQL, `index.html` displays them | Unsupported question returned no evidence. Correct mixed-source Q13 and Q14 were verified in targeted runs; some earlier responses missed a claim or comparison | A valid quote establishes provenance, but semantic support still needs review, especially for hybrid conclusions | PARTIAL |
| 6 | Follow-ups and restart persistence | `app.py` stores turns and resolves verified reference keys. `index.html` persists the UUID and supports recovery links | Browser Q1–Q3 verified exact follow-up values. Isolated Uvicorn restart used a different PID and restored turns. A real chat was recovered by UUID | A different browser session may need its recovery link. This is local single-user storage | PASS |
| 7 | Download ordered timestamped PDF with answer evidence | `chat_export.py`, FastAPI endpoint, and browser download link | Browser downloaded a PDF; page images and extracted text showed messages, timestamps, evidence and observed errors | The final accepted transcript remains a submission task. User and assistant labels share the turn's stored timestamp | PASS |
| 8 | Per-message web search with source URLs | No search UI or search retrieval | Skipped Q17–Q18 under the optional-feature rule | Add only after a clean core evaluation | FAIL · optional |
| 9 | Create, list, and switch chats with isolated history | Backend chat IDs isolate turns. A recovery link restores a known chat | A different ID returned no prior history; a user-facing chat manager was absent | Implement New Chat, history list and switching if attempting bonus | FAIL · optional |
| 10 | Inline bar, line and pie charts with provenance and export support | Current UI renders data tables only | Skipped Q15–Q16 and Q19 under the optional-feature rule | Implement visualization and PDF chart support if attempting bonus | FAIL · optional |

## Evaluation evidence

The authoritative prompt wording and results are summarized below. Values were checked against the underlying CSVs and dated documents, separately from the model outputs. Verified across runs does not mean every browser attempt passed.

| ID | Actual matching answer observed |
|---|---|
| 1 | Connaught Place, Vikram Sethi, INR 5,839,148.75. A separate recovered attempt returned an incorrect INR 6,103,958. |
| 2 | Aarav Kulkarni 815,723.40, Ishaan Sharma 609,659.80, Varun Mishra 437,761.95 INR. Reverified through the browser after fixing key resolution. |
| 3 | Nexora X12 Pro, Not as described. The recovered chat has the matching result. |
| 4 | 1 customer, Kabir Kapoor. |
| 5 | South 916,002.70, West 569,024.40, East 329,242.20, North 141,624.95 INR. |
| 6 | 30 days, 2025-09-01 policy, section 1. |
| 7 | 5 business days, 2025-09-01 policy, section 3. |
| 8 | 48 hours, older 2024-04-01 policy, page 1. |
| 9 | No, 2025-01-15 policy, section 5. |
| 10 | Bengaluru or Hyderabad, hybrid three days in office, INR 16–24 LPA. 2025-10-20 JD, page 1. |
| 11 | Ananya Rao, Head of Data Science. 2025-03-10 JD, Key Details. Verified in the recovered chat. |
| 12 | 10% for one year and 18% for two, 2026-02-01 terms, Price. Up to two claims per product per year is stated in the older 2024-07-01 terms. |
| 13 | Ineligible after 12 days against a seven-day limit. Platinum fee waived within the window. Both table and September policy sources verified. |
| 14 | 3 in-store and 6 online delivered orders at Andheri during the closure month. The in-store activity conflicts with the notice. |
| 15–19 | Optional charts, web, and chat-switching tests skipped. |
| 20 | Restart and restoration independently verified. An early summary exists in the recovered chat. Repeat after the final verified questions. |

## Tests and failures

- **18 automated cases passed** in the current backend suite and again after installing dependencies in a fresh virtual environment. The framework reports a Starlette TestClient dependency deprecation warning. The test suite covers upload edge cases, SQL allowlisting, canonical references, money precision, source verification, origin and Host checks, plus both fallback directions and the both-limited case.
- Browser checks passed for responsive display, uploads, SQL and citation rendering, saved chats, PDF download, a backend restart and Markdown safety. The full qualification run did not pass as one transcript. One browser attempt hit provider quota for most questions, and a paced alternate-model attempt passed Q1–Q5 before encountering document-routing errors and quota. Later focused retests passed the missing document routes.
- Independent live SQL verified the four regional totals, three consecutive row numbers, and refusal to execute a write. The file validation checks covered malformed CSV, broken PDF/DOCX, empty inputs, an oversized file and unsupported extensions.
- Generalization checks covered new CSV names and joins, unseen document versions, old-only facts, missing evidence, duplicate CSV uploads and context isolation. Broad concurrent-upload load, arbitrary international date formats, and production authentication were not exhaustively verified. A clean virtual environment on this workstation installed the documented dependencies and passed the suite.
- The project was inspected as a local folder. There was no Git repository metadata in that folder at inspection, so remote accessibility, commit history and secret scanning of published history are unverified. The local `.env` is excluded by `.gitignore`.

## Fixes and remaining work

| Issue found | Change or next action |
|---|---|
| Wrong CSV category literal; invalid generated SQL | Added observed categories, verified aliases and a bounded retry for recognized schema errors. |
| Follow-up selected the wrong store | Resolved the reference from previous verified rows, found the canonical key from uploaded data, and rejected queries that omitted the reference. |
| Floating-point currency artifacts | Rounded monetary result fields for display without changing non-currency measurements. |
| Missed source metadata, unsupported quotes and older document facts | Preserved named sections, added quote matching and an extractive path for clearly matched duration questions. |
| Mixed-source response returned only SQL rows | Added hybrid intent checks, evidence-backed conclusions, channel separation, and independent evaluation of hypothetical fees. |
| Browser lost the chat ID after restart | Added persistence through SQLite, a cookie fallback and UUID recovery links. |
| Provider quotas stopped question batches | Honor short retry intervals and switch to the alternate Groq GPT-OSS model once on HTTP 429. Two limited models still block completion. |
| Missing Markdown formatting | Added a safe subset for headings, emphasis, lists and code. Verified in Edge without interpreting pasted HTML. |

## Technical and submission checklist

- **Implemented** · FastAPI backend, plain JavaScript frontend, Groq-compatible planning, SQLite persistence, local setup and environment template. The assignment permits these technology choices. The app is served by the same Uvicorn process as its API.
- **Documented** · Setup from a local folder, architecture diagram, mapping and known limitations. The Python code remains explainable without a vector database or agent framework.
- **Pending** · Clean app-exported `evaluation/chat1.pdf` after all required questions and restart. Apply the single-chat rule. `chat2.pdf` and `chat3.pdf` are not applicable.
- **Pending** · Reviewer-accessible GitHub repository with source, README, exported evaluation PDF and meaningful commit history. Never track the active `.env`.
- **Pending** · A 10–15 minute explainer with webcam and voice. Start with an empty app, demonstrate built features in one continuous take using own questions, then explain architecture, code, a design trade-off and a real failure. Share with reviewer access.
- **Retain privately** · Full, unedited AI coding sessions for a possible live round. The assignment requires preserving the logs without submitting them.

**Run from PowerShell**

```powershell
Set-Location 'D:\codemonk_assignment_final'
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --env-file .env
```

The working `.env` needs a Groq key for hosted reasoning. The database, local key and existing user chat history were preserved.


### Latest recovered-chat attempt

Q11 returned the correct Ananya Rao answer and citation. Q12 returned HTTP 422 because both upstream Groq models returned HTTP 429. Both models still returned a quota limit after waiting through the provider’s indicated reset. Q13 and Q14 were not retried in this recovered chat after that blocker. Earlier independently verified targeted runs for Q12–Q14 remain historical evidence. This recovered chat contains retries and an incorrect Q1 attempt, so it was not placed in the official evaluation directory.

## Exact evaluation prompts

1. Which store had the highest revenue in 2025, and who manages it?
2. Who were the top 3 customers by spend at that store in 2025?
3. Which product was returned most often, and what is its most common return reason?
4. How many Platinum customers whose home city is Bengaluru bought a laptop in Q1 2026? Name them.
5. What is the total refund amount by region?
6. What is the return window for Gold members?
7. How many business days does a refund take?
8. How soon must a customer report a product damaged on delivery?
9. Are opened earbuds returnable?
10. What is the location, work mode and salary range for the Machine Learning Engineer role?
11. Who does the Machine Learning Engineer report to?
12. How much does VoltCare cost, and is there a limit on the number of claims?
13. Kavya Kapoor wants to return the phone from order O00174, 12 days after delivery. Is that allowed, and would a restocking fee apply if it were within the window?
14. The store operations notice says one store was closed in December 2025. Does the order data agree with that?
15. Show a bar chart of total revenue by product category for 2025. **Optional and skipped.**
16. Show a line chart of smartphone units sold per month in 2025. **Optional and skipped.**
17. With web search off: What is Amazon India's return window for smartphones? **Optional and skipped.**
18. Turn web search on and ask the same question, then: How does that compare with VoltKart's smartphone return window? **Optional and skipped.**
19. Switch from Chat 2 back to Chat 1 and ask: Show the result of my first question as a bar chart of the top 5 stores. **Optional and skipped.**
20. Restart the backend, reopen Chat 2, and ask: Summarize what we discussed so far.
## Deployment and GitHub review

Live Gemini accepted a synthetic request. Current regressions passed 22 tests. Follow-up auditing corrected decimal division in generated SQLite, separate primary and secondary frequency rankings, grouped metrics routing, and preservation of verified SQL scope in hybrid conclusions. The question-by-question evidence is in EVALUATION_CHECKLIST.md.

The Render configuration was exercised locally in hosted mode, including Basic authentication, same-origin upload, a dedicated mock mount path, health checks, and storage after a change of process ID. This verifies app behavior locally. A Render service and a shared URL have not been created. The cost and setup steps are in DEPLOYMENT.md.

Local Git commits were prepared on codex/submission-ready. GitHub returned 404 for the named repository, and the connected account was tanujaratan. Remote branch state and write access could not be verified. No files were pushed.
