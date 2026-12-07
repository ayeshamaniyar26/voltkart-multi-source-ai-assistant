# VoltKart evaluation results

## 7 December verification

The live evaluation uploaded all 15 sample sources into a clean workspace and ran 19 prompts through the FastAPI application with the configured model providers. All 19 matched their evaluation checks. The checks used independent CSV calculations and dated source passages. Q20 ran after terminating and restarting Uvicorn against the same SQLite database.

| Export | Verified in this run | Status |
|---|---|---|
| [chat1.pdf](evaluation/chat1.pdf) | Q1–Q5, Q15–Q16 and Q19 | 8 passed |
| [chat2.pdf](evaluation/chat2.pdf) | Q6–Q14 and Q20 | 10 passed |
| [chat3.pdf](evaluation/chat3.pdf) | Q17 | 1 passed. Q18 requires a live Tavily key. |

The final suite passed 33 tests. Edge exercised the responsive layout, drag-and-drop upload, actual chart values, saved chat switching and deletion, source deletion, and PDF download. A regression caused Q9 to abstain intermittently. The final run recovered the cited exclusion from the January 2025 policy. An unseen shipment dataset and policy fixtures provided additional generalization coverage.
