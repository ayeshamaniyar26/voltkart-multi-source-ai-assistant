# VoltKart final verification report

## Verdict

**18 of 18 applicable evaluation prompts passed in the final live rerun.** Q17 and Q18 are not applicable. **Web Search: Not implemented.** The backend was restarted and both the repaired join and Chat 2 remained available.

| Requirement | Status | Evidence |
|---|---|---|
| 1. Chat interface | PASS | Edge submitted SQL and policy questions, displayed result tables, expandable code, and errors. Edge also checked Markdown emphasis. The existing formatter and expandable code remain in use. |
| 2. File upload | PASS | Edge uploaded CSV, PDF, DOCX and TXT through the UI, then used them to answer questions. A later upload and an invalid CSV were both exercised. |
| 3. Related CSV table queries | PASS | Q1–Q5 passed. Independent Python calculations verified the joins and values. Six SQL aliases had the expected row counts. |
| 4. Dated document queries | PASS | Q6–Q12 passed. September Gold terms gave 30 days, January historical terms gave 20, and older-only facts retained their dated citations. |
| 5. Citations | PASS | Edge opened SQL and cited document page and sections. The PDF review confirmed citation placement for evaluated factual answers. |
| 6. Conversation memory | PASS | Q2 resolved the store from Q1. Q19 reused the first question’s scope. Q20 restored and summarized nine saved turns after a process restart. A separate Edge follow-up also resolved the second row and returned its order status and count. |
| 7. PDF export | PASS | An Edge download reopened with timestamped turns, table SQL and document citations. Application recheck exports included charts and result counts. |
| 8. Multiple chats | PASS | Edge created, renamed, switched and reopened a chat. A new chat had no prior turns. The live run used three distinct named chats. |
| 9. Charts | PASS | Live bar and line outputs matched all independently calculated points for Q15, Q16 and Q19. Edge also rendered a live pie chart from the orders table. The automated suite exercised bar, line and pie values and exports. |
| Web search | NOT APPLICABLE | Intentionally removed from the UI, FastAPI routes and answer pipeline, the exporter, and the environment template. |
| Additional Excel export | PASS | The regression suite verifies typed values, complete result scoping, provenance and safe literal text. |

## Database root cause and repair

The active local SQLite database contained five CSV registrations. It lacked `order_items.csv` and recorded two failed Q1 turns with `no such table: order_items`. The engine maps uploaded filenames to unique query aliases, backed by real per-upload SQLite tables. A registry with no order-items upload therefore had no corresponding alias. The recorded evidence establishes the file was missing at diagnosis. It does not establish why the earlier upload was absent.

I uploaded the original 1,329-row `order_items.csv` through `POST /api/sources` in the existing workspace. No fake rows or sample-specific initialization were added. Table creation and registration already share a SQLite transaction. The query engine now lists available CSV names and advises checking **Table schema** or uploading the missing file. The planner is instructed to deduplicate identifiers for count-and-name questions.

| SQL alias | Verified count |
|---|---:|
| stores | 8 |
| customers | 140 |
| products | 22 |
| orders | 900 |
| order_items | 1,329 |
| returns | 64 |

The real `order_items JOIN orders USING(order_id)` returned **1,329** before and after restarting Uvicorn. The final evaluation also loaded all 15 original sources into a separate SQLite database and checked all six aliases and the restart join there.

## Original PDFs versus the final live run

I extracted ordered turns and visually reviewed the three **published originals**, with 6, 6 and 1 pages. I also parsed the corresponding local copies. Both sets contain the expected prompts and cited results for the archived scope. Original chart pages contain charts and their underlying tables. An exported transcript can show the follow-up answer, while the UI switching and actual process restart were independently tested. The original Q4 PDF lists the correct person, but does not spell out the count and its query does not deduplicate. Newly downloaded SQL PDFs now state the result-row count.

| Q | Expected based on sources | Actual original PDF answer | Live application result | Citation correct? | Status |
|---|---|---|---|---|---|
| 1 | Connaught Place, Vikram Sethi, INR 5,839,148.75 | Same store, manager, value | Same | Yes, orders, items, stores and SQL | PASS |
| 2 | Aarav Kulkarni 815,723.40, Ishaan Sharma 609,659.80, Varun Mishra 437,761.95 | Same ranked customers and totals | Same ranking from the prior store | Yes, cited SQL scoped to S04 | PASS |
| 3 | Nexora X12 Pro, Not as described | Correct product and reason, 4 occurrences of that reason | Same. Independent full-product count was 9 | Yes, separate product and reason aggregation | PASS |
| 4 | One distinct buyer, Kabir Kapoor | Correct name, count implicit in one row | One result, C0037 Kabir Kapoor | Yes for the sample. Original SQL lacks deduplication | PARTIAL for archived presentation, live check passed |
| 5 | East 329,242.20, North 141,624.95, South 916,002.70, West 569,024.40 INR | Same four totals | Same four totals | Yes, four-table regional aggregation | PASS |
| 6 | Gold return window 30 days | 30 days | 30 days | Yes, 2025-09-01 TXT, §1 | PASS |
| 7 | Refund in five business days | Five business days | Five business days for approved refunds | Yes, 2025-09-01 TXT, §3 | PASS |
| 8 | Damage reports within 48 hours | 48 hours | 48 hours with photos | Yes, 2024-04-01 PDF, p. 1 | PASS |
| 9 | Opened earbuds are ineligible | Ineligible | Ineligible | Yes, 2025-01-15 DOCX, §5 | PASS |
| 10 | Bengaluru or Hyderabad, hybrid, INR 16–24 LPA | Same | Same, with three office days | Yes, 2025-10-20 PDF, p. 1 | PASS |
| 11 | Reports to Ananya Rao | Ananya Rao, Head of Data Science | Same | Yes, 2025-03-10 DOCX, Key Details | PASS |
| 12 | One year 10%, two years 18%, older limit of two claims per product per year | Same charges and older limit | Same, with both dates | Yes, 2026-02-01 Price and 2024-07-01 Claims | PASS |
| 13 | 12 days exceeds seven days, Platinum fee waived if timely | Same | Same after category-rule fix | Yes, order SQL and September §§1–2 | PASS |
| 14 | Three in-store deliveries conflict with closure, six online separate | Same | Same | Yes, December count SQL and notice p. 1 | PASS |
| 15 | Six revenue totals from delivered order lines | Six matching category totals and bar chart | Six matching bar points | Yes, executed category revenue SQL | PASS |
| 16 | Twelve monthly smartphone unit totals | Twelve matching monthly counts and line chart | Twelve matching line points | Yes, executed query and date range | PASS |
| 17 | Original optional web-off question | Archived abstention with Off displayed | Skipped | N/A | NOT APPLICABLE |
| 18 | Original optional web-on question and comparison | No answer in the original | Skipped | N/A | NOT APPLICABLE |
| 19 | Top five 2025 stores in the original question’s scope | Matching five totals and bar chart | Matching five totals after switching contexts | Yes, cited SQL preserves 2025 and Delivered scope | PASS |
| 20 | Reopen Chat 2 after restart and summarize | Prior questions and supporting evidence | Same nine earlier turns restored and summarized after a new process started | Yes, saved source quotes and computations | PASS |

The new downloads are clearly labeled [Chat 1 recheck](../evaluation/recheck/chat1.pdf) and [Chat 2 recheck](../evaluation/recheck/chat2.pdf). The current [Chat 3 isolation demo](../evaluation/chat3.pdf) records an empty history before a fresh query, then shows 68 cancelled and 832 delivered orders. The counts were checked directly against the source CSV. The previous Chat 3 transcript remains in Git history.

## Bugs found and fixes

- A missing CSV alias produced an opaque SQLite error. The original file is now loaded in the active workspace, and the error identifies available aliases and the recovery action.
- Q13 intermittently applied the general Platinum policy when synthesis returned only a fee citation. The comparison now retrieves the product-category exception directly from the dated evidence, then uses the waiver from the same policy family and date. A different-product regression verifies this.
- Q9 sometimes depended on a malformed planner response. The app can now use an explicit eligible/ineligible rule directly when the source evidence supports it. A malformed query-planning response gets one retry.
- PDF result tables omitted the visible row count. The exporter appends it, or indicates when results were capped. Saved chat titles can now be renamed and appear in newly exported PDFs.

## Fresh-machine setup and GitHub

The final automated regression suite passed 37 tests. One FastAPI TestClient deprecation warning remains.

A fresh clone of GitHub `main` was downloaded and dependencies were installed into a new virtual environment. `pip check` passed. With that interpreter and an isolated SQLite path, the corrected source served the browser page, began with an empty library, uploaded a two-row CSV, and computed a sum of 13 with no model key. The corrected README gives the clone-to-browser commands and explains that the sample bundle is supplied separately. The existing workspace database and its chats were retained.

The repository uses one root frontend file and a FastAPI backend with tests, configuration examples, historical evaluation PDFs, and project reports. The original GitHub commit history is retained. Actual environment files, virtual environments, local data and coding logs are excluded from the submission. This audit covers functional checks and regression tests, rather than a penetration or sustained-load test. Provider variability, scanned PDFs without extractable text and ambiguous schemas remain limitations.

## Manual-testing readiness check

The active workspace lists all 15 sources. The order-items join returned 1,329. The first browser rerun exposed an ordinal follow-up returning Delivered instead of the second result, Cancelled. Direct requests for a numbered result now reuse the saved SQL row and its computation citation. A regression using a different uploaded table verifies that this path does not call the model planner. The published original PDFs were cross-checked again against independently computed CSV values. The historical Q4 count limitation remains documented above.
