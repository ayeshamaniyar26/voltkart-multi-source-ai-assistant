# Assignment verification matrix

| Requirement | Implementation | Verification |
|---|---|---|
| Formatted web chat | Conversation panel, result tables, expandable SQL and excerpts | Browser flow verified. Markdown headings, lists, emphasis, and code passed a browser check. Advanced syntax remains limited. |
| Upload CSV, PDF, DOCX, TXT | `POST /api/sources`, source library | All 15 sample sources, malformed inputs, new uploads, duplicate CSV |
| Exact joined-table answers | SQLite execution, inferred SQL, uploaded data dictionary, observed categories | Q1–Q5, independently aggregated CSVs, unseen branch join |
| Dated document answers | Document extraction and bounded evidence retrieval, dated conflict instructions | Q6–Q12, unseen policy versions and older-only facts |
| Mixed sources and citations | Verified SQL rows and evidence IDs with extract-backed quotes | Q13–Q14, missing-source test, citation regression test |
| Conversation memory | SQLite turns, per-browser ID and cookie fallback | Q2, browser refresh, independent backend process restart, Q20 |
| Chat PDF export | Browser download and timestamped export from persisted turns | PDF text inspection, visual browser download, export regression test |
| Multiple chats and charts | Named isolated saved chats, bar/line/pie | Q15–Q16 and Q19 verified. |
| Web search | Not implemented | Q17 and Q18 are not applicable. |
| Secret handling | Local ignored `.env` and checked-in template | Setup review and SQL read-only checks |

See docs/FINAL_VERIFICATION_REPORT.md for the requirement statuses, source references and actual evaluation results.
