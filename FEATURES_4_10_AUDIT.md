# VoltKart Features 4–10 audit

The implementation retains the existing FastAPI app, browser JavaScript, SQLite tables, provider fallback, and PDF exporter. The reference supplied workflow ideas. VoltKart uses its own UI and code.

| Feature | Implementation | Evidence and status |
|---|---|---|
| 4. Document retrieval | PDF, DOCX and TXT extraction with page or section locators. New documents store sparse lexical vectors with their chunks in SQLite. Weighted retrieval ranks chunks at question time. Older stored chunks are embedded on read when needed. | Verified with uploaded PDF/DOCX/TXT and the current, older-only and historical-policy questions. The embeddings are lexical. No external vector service or pretrained semantic model is required. |
| 5. Dated versions | The source library displays dates and version status. Explicit historical questions narrow retrieval by date. Current-policy questions retain older evidence for facts omitted by the latest revision. | September Gold window returned 30 days. January 2025 returned 20 days. The latest warranty price and the older claims limit were verified together. |
| 6. Citations | Document answers cite filename, date, location and a validated quote. SQL-backed answers show the exact query and tables. Web citations require a matching excerpt and include the source URL. | Verified document, table and hybrid evidence. The Tavily API fixture rejects a mismatched quote. |
| 7. Memory and persistence | Follow-up context is scoped to the current chat. SQLite stores turns and citations, with additional first-question scope for chart follow-ups. | Q2 resolved the correct store. An actual Uvicorn process restart restored the same SQLite conversation; a different chat had separate history. |
| 8. Multiple chats | Create, filter, switch and delete saved conversations. Deletion is confirmed. Files remain shared across chats within the workspace. | Edge exercised creation, switching and deletion; isolated histories were checked directly through the API. |
| 9. PDF export | The current chat exports its title, messages, dates, citations, charts and web setting. | An Edge download produced a readable PDF with chart values and the SQL citation. Assignment archives are separately listed in the evaluation checklist. |
| 10A. Web search | An optional per-message setting queries Tavily only when enabled, and displays external links separately. | Web-off and citation checks passed. Live web-on evaluation is pending a Tavily key. The provider transport was tested using a controlled response. |
| 10B. Charts | Bar, line and pie graphics render from the executed SQL. Exact values and source SQL remain visible and exportable. | All three chart types were PDF-tested. The assignment bar, line and history-based top-five charts were independently checked against the uploaded CSVs in actual app runs. |

## 7 December verification

The live evaluation uploaded all 15 sample sources into a clean workspace and ran 19 prompts through the FastAPI application with the configured model providers. All 19 matched their evaluation checks. The checks used independent CSV calculations and dated source passages. Q20 ran after terminating and restarting Uvicorn against the same SQLite database.

| Export | Verified in this run | Status |
|---|---|---|
| [chat1.pdf](evaluation/chat1.pdf) | Q1–Q5, Q15–Q16 and Q19 | 8 passed |
| [chat2.pdf](evaluation/chat2.pdf) | Q6–Q14 and Q20 | 10 passed |
| [chat3.pdf](evaluation/chat3.pdf) | Q17 | 1 passed. Q18 requires a live Tavily key. |

The final suite passed 33 tests. Edge exercised the responsive layout, drag-and-drop upload, actual chart values, saved chat switching and deletion, source deletion, and PDF download. A regression caused Q9 to abstain intermittently. The final run recovered the cited exclusion from the January 2025 policy. An unseen shipment dataset and policy fixtures provided additional generalization coverage.

## Bugs found and fixed

- SQLite can return numeric values as text. Charts now parse only valid finite numeric values from the query result.
- A follow-up chart could omit the original date filter. A top-N chart can now reuse the first query with its original filters, changing the result limit only.
- An out-of-scope retailer question could pick a similar VoltKart policy. The app now checks the named retailer before using local policy evidence.
- A chart could export without the web setting. PDF output now includes both the chart and its per-message search state.

## Remaining handover

- The workspace uses shared sources. It is designed for one operator or a trusted reviewer with the demo password. There is no multi-user tenant isolation.
- Live Tavily verification requires `TAVILY_API_KEY`. Use the ignored `.env` file locally or Render environment settings.
- GitHub returned 404 for the supplied remote in the connected account. The local branch is `codex/submission-ready`. Verify that the correct account can open the repository and inspect its existing branches before pushing.
