# VoltKart evaluation checklist

**Scope** · Actual browser runs and targeted reruns on the supplied bundle. Completed means a correct, cited result was observed. It does not claim that one export contains all accepted turns. Q15–Q19 are optional in the assignment and remain unimplemented.

| Q | Assignment question | Status | Evidence |
|---|---|---|---|
| 1 | Which store had the highest revenue in 2025, and who manages it? | Completed | Correct browser result after the decimal-division fix. Connaught Place, Vikram Sethi, INR 5,839,148.75. |
| 2 | Who were the top 3 customers by spend at that store in 2025? | Completed | Correct browser follow-up with canonical store identity and three exact spend totals. Aarav Kulkarni 815,723.40, Ishaan Sharma 609,659.80, Varun Mishra 437,761.95 INR. |
| 3 | Which product was returned most often, and what is its most common return reason? | Completed | Correct rerun after separating aggregation stages. Nexora X12 Pro leads with 9 returns; Not as described is its most frequent reason with 4. |
| 4 | How many Platinum customers whose home city is Bengaluru bought a laptop in Q1 2026? Name them. | Completed | Browser and independent CSV check both found one qualifying customer, Kabir Kapoor. |
| 5 | What is the total refund amount by region? | Completed | Targeted rerun after grouped-metric routing matched all regions. South 916,002.70; West 569,024.40; East 329,242.20; North 141,624.95 INR. |
| 6 | What is the return window for Gold members? | Completed | Correct browser result cited the 2025-09-01 return policy. Gold members generally have 30 days. |
| 7 | How many business days does a refund take? | Completed | Browser and extraction retest cited the 2025-09-01 policy. 5 business days. |
| 8 | How soon must a customer report a product damaged on delivery? | Completed | Browser and extraction retest cited the older 2024-04-01 policy. 48 hours. |
| 9 | Are opened earbuds returnable? | Completed | Correct browser result cited the 2025-01-15 eligibility section. Opened earbuds are ineligible. |
| 10 | What is the location, work mode and salary range for the Machine Learning Engineer role? | Completed | Verified browser result had Bengaluru or Hyderabad, hybrid 3 office days, and INR 16–24 LPA, cited to the 2025-10-20 job description. Another browser run returned no evidence. |
| 11 | Who does the Machine Learning Engineer report to? | Completed | Verified browser and recovered-chat response cited the older 2025-03-10 job description. Ananya Rao, Head of Data Science. |
| 12 | How much does VoltCare cost, and is there a limit on the number of claims? | Completed | Targeted post-fix result cited 2026 pricing of 10% and 18% and the older 2024 numeric limit of 2 per product per year. |
| 13 | Kavya Kapoor wants to return the phone from order O00174, 12 days after delivery. Is that allowed, and would a restocking fee apply if it were within the window? | Completed | Verified browser result cited the order/item/customer data and the 2025-09-01 return policy. Day 12 is outside the 7-day window. The Platinum fee would be waived if within the window. |
| 14 | The store operations notice says one store was closed in December 2025. Does the order data agree with that? | Completed | Earlier correct browser run established 3 in-store and 6 online delivered orders at Andheri. Verified that the in-store activity conflicts with the closure notice. A later run lost scope in the prose; the app now supplies verified SQL filters during synthesis. |
| 15 | Show a bar chart of total revenue by product category for 2025. | Not Run | Optional chart feature is absent. |
| 16 | Show a line chart of smartphone units sold per month in 2025. | Not Run | Optional chart feature is absent. |
| 17 | With web search off: What is Amazon India's return window for smartphones? | Not Run | Optional per-message web search control is absent. |
| 18 | Turn web search on and ask the same question, then: How does that compare with VoltKart's smartphone return window? | Not Run | Optional web search and cross-source web comparison are absent. |
| 19 | Switch from Chat 2 back to Chat 1 and ask: Show the result of my first question as a bar chart of the top 5 stores. | Not Run | Optional chat switching UI and charts are absent. |
| 20 | Restart the backend, reopen Chat 2, and ask: Summarize what we discussed so far. | Completed | Browser evaluation restarted an independent backend process and recovered the same chat, then the summary used saved messages. Export acceptance is a separate check. |

## Submission export

The brief calls for **one app-generated `evaluation/chat1.pdf`** for this single-chat implementation. The evaluation transcript must have the exact prompts, correct results, citations, and the summary after a real process restart. The Q1 decimal-division and Q3 aggregation regressions were fixed. A source-free response or a contradictory answer makes a run unsuitable as the official export.

## Local handover

The existing project is at `D:\codemonk_assignment_final`. The single-service layout retains `index.html` at the root with FastAPI and engine modules alongside it. The tests, deployment documentation, and both report formats are included. The uploaded SQLite database and real API keys are ignored. The assignment-provided sample bundle is used for evaluation and can be uploaded from the original archive.

GitHub returned 404 for the target from both the unauthenticated Git check and the connected account `tanujaratan`. Local commits were created on `codex/submission-ready`; nothing was pushed. The hosted setup passed local authenticated upload, health check and mounted-data restart tests. A live Render service has not been provisioned.
