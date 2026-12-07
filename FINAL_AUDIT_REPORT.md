# VoltKart final submission audit

This audit uses the original eight-page assignment PDF, the six linked CSV files, eight dated documents, and their data dictionary. FastAPI serves both the browser workspace and the API, so the repository keeps its existing single-service layout.

## Requirements

| Requirement | Status | Test evidence |
|---|---|---|
| 1. Web chat | Verified | Edge submitted real SQL and plain-English chart questions and displayed results, progress, citations and a canvas chart. Existing formatting tests exercise Markdown, tables and code. |
| 2. File upload | Verified | All 15 sample sources uploaded in an isolated application. Edge drag-and-drop, subsequent upload, and source removal were exercised. The regression suite covers malformed and unsupported files. |
| 3. Related tables | Verified on tested inputs | The sample questions were checked against independently calculated results. An unseen catalog and ledger join returned 7 Cameras and 2 Tripods. SQL and its table names appear together. |
| 4. Dated documents | Verified on tested inputs | September Gold policy returned 30 days, January returned 20 days, and older-only damage terms retained their original date. The suite covers separately authored version fixtures. |
| 5. Citations and abstention | Verified on tested inputs | SQL, source tables, document filename, date and locator appeared in the cited runs. Unsupported web-off questions abstained. Quotes are checked against extracted text. |
| 6. Conversation memory | Verified | The top-three follow-up used the winning store. Actual process restart retained SQLite history. Browser and API checks verified chat isolation. |
| 7. Chat PDF | Verified | Edge downloaded the PDF. A parser confirmed saved data, citation, chart title and web state. The sample exports were rendered and reviewed. |
| 8. Per-message web toggle | Partially verified | Q17 web-off passed. A controlled provider response verified web-on parsing, URL attribution and unmatched-quote rejection. Live Q18 needs a working TAVILY_API_KEY in the active environment. |
| 9. Multiple chats | Verified | Edge created, switched and removed saved chats. API tests checked isolation and the top-five follow-up. |
| 10. Bar, line and pie charts | Verified on tested inputs | Q15, Q16 and Q19 matched independently calculated values. Edge displayed a chart. Automated tests inspected exported chart data and exercised all three types. |
| Extra. Excel export | Verified | Edge downloaded a readable XLSX. The API test checked two result tabs, numeric types, exact headings, source tables, computed totals, worksheet scoping and exclusion of truncated results. Formula-like text remained literal. |

## Technology audit

| Layer | Required | Integrated implementation | Verification and configuration |
|---|---|---|---|
| Frontend | Any | HTML, CSS, JavaScript, Canvas and browser streaming in index.html | Edge exercised 320 × 568, 390 × 844, 630 × 700, 768 × 1024, 1180 × 768 and 1440 × 900. The composer was within the viewport, with no page-level horizontal overflow and both exports, the chart and the result container inside the chat panel. |
| Backend | Python and FastAPI | app.py, Uvicorn and multipart uploads | API tests and live browser run passed. One Starlette TestClient deprecation warning remains. |
| AI | Any library | table_engine.py, document_engine.py and workspace_features.py. Custom read-only SQL planning and sparse lexical passage ranking. | Grounding, version and abstention cases tested. LangChain and LangGraph are not dependencies. |
| LLM | Hosted or local | OpenAI-compatible planning endpoint with Groq and Gemini fallback | Live configured-provider runs and controlled quota-fallback tests. Reviewer supplies credentials. |
| Web | Any search API | Tavily in workspace_features.py | Web-off and controlled responses verified. Live credentials pending. |
| Storage | Persistent | SQLite for uploads, extracted evidence and chat history | Same database restored after terminating and restarting Uvicorn. |
| Exports | PDF, plus requested Excel | ReportLab in chat_export.py and openpyxl in excel_export.py | Browser downloads reopened successfully. Excel contains one tab per complete SQL result and a Sources and SQL tab. |

## Regression findings and limits

The refreshed blue workspace keeps the existing views and APIs. Download controls sit together and Excel appears when a complete SQL result is available. XLSX export writes uploaded text as strings, including cells beginning with an equals sign. The closure comparison now relies on recorded in-store orders. An explicit reporting-line field can resolve an older-only job fact when a model abstains. SQL read-only checks, bounded results and origin validation are covered by regressions. This review did not include a penetration test or sustained load test. Free model quotas, lexical retrieval, scanned PDFs without text, and ambiguous joins remain limitations. Check model interpretations against their displayed evidence.

## Submission evidence

- 35 pytest tests passed.
- Final live rerun matched 19 of 19 executed checks. Q18 remained blocked by runtime configuration.
- Browser download checks reopened the Excel and PDF files. The responsive result table is keyboard-focusable, and the tested mobile confirmation dialog fit its viewport.
- [Chat 1](evaluation/chat1.pdf), [Chat 2](evaluation/chat2.pdf) and [Chat 3, partial](evaluation/chat3.pdf) are actual application exports.
- GitHub read access showed no existing refs. The push to main returned HTTP 403 because the authenticated account, adibaclg, lacks write access to the repository. The submission remains committed locally. The required voice-and-webcam video is a separate remaining deliverable.
