# VoltKart interview testing guide

## A. Start VoltKart on Windows

Open VS Code and select **File → Open Folder**, then open `D:\codemonk_assignment_final`. Open a PowerShell terminal and run the following. If you are on a new machine, clone the GitHub repository first and enter the cloned folder instead.

```powershell
Set-Location 'D:\codemonk_assignment_final'
py -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

If PowerShell blocks activation, continue with the explicit `.\.venv\Scripts\python.exe` commands. Open `.env` in VS Code and set `CHAT_MODEL_KEY` with your Groq key for the configured endpoint, or set `GEMINI_API_KEY` for Gemini. Save the file. SQL mode works without an LLM key.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --env-file .env
```

Open [VoltKart](http://127.0.0.1:8000/). FastAPI serves the frontend and the backend in one process, so there is no frontend installation or second startup command. Press **Ctrl+C** in the Uvicorn terminal to stop both. Run the same startup command again to restart. Keep your project’s `data/sources.db` and use the same database path and browser URL.

## B. Exact evaluation questions

Use **Plain English**. Click **Chats → New chat**, then **Rename** to label the conversation. Use **Chat 1 – Tables and Charts**, **Chat 2 – Documents and Hybrid**, and **Chat 3 – Multiple Chat Testing**. Keep the original numbering.

| Chat | Question to type | Feature | What to show |
|---|---|---|---|
| 1 | **Q1.** Which store had the highest revenue in 2025, and who manages it? | Joins and totals | VoltKart Connaught Place, Vikram Sethi, INR 5,839,148.75. Open Sources and SQL. |
| 1 | **Q2.** Who were the top 3 customers by spend at that store in 2025? | Follow-up memory | Aarav Kulkarni, Ishaan Sharma, Varun Mishra. Ask immediately after Q1 without repeating the store. |
| 1 | **Q3.** Which product was returned most often, and what is its most common return reason? | Two-stage aggregation | Nexora X12 Pro, Not as described. |
| 1 | **Q4.** How many Platinum customers whose home city is Bengaluru bought a laptop in Q1 2026? Name them. | Unique people and filters | One qualifying customer, Kabir Kapoor. |
| 1 | **Q5.** What is the total refund amount by region? | Four-table join | East 329,242.20, North 141,624.95, South 916,002.70, West 569,024.40 INR. |
| 2 | **Q6.** What is the return window for Gold members? | Latest policy | 30 days, September 2025 policy, section 1. |
| 2 | **Q7.** How many business days does a refund take? | Policy retrieval | Five business days, September 2025 policy, section 3. |
| 2 | **Q8.** How soon must a customer report a product damaged on delivery? | Older-only PDF evidence | 48 hours, April 2024 policy, page 1. |
| 2 | **Q9.** Are opened earbuds returnable? | Older-only DOCX evidence | Ineligible, January 2025 policy, section 5. |
| 2 | **Q10.** What is the location, work mode and salary range for the Machine Learning Engineer role? | Newer job description | Bengaluru or Hyderabad, hybrid, INR 16–24 LPA. |
| 2 | **Q11.** Who does the Machine Learning Engineer report to? | Older-only job detail | Ananya Rao, Head of Data Science. |
| 2 | **Q12.** How much does VoltCare cost, and is there a limit on the number of claims? | Facts from two dated versions | 10% for one year, 18% for two years. The July 2024 terms state two claims per product per year. |
| 2 | **Q13.** Kavya Kapoor wants to return the phone from order O00174, 12 days after delivery. Is that allowed, and would a restocking fee apply if it were within the window? | Hybrid policy and data | Outside the seven-day limit. Platinum fee waiver applies if within the window. Show both citation types. |
| 2 | **Q14.** The store operations notice says one store was closed in December 2025. Does the order data agree with that? | Hybrid comparison | Three delivered in-store orders contradict the closure. Six online orders appear separately. |
| 1 | **Q15.** Show a bar chart of total revenue by product category for 2025. | Bar chart | Six category values, chart labels, and source SQL. |
| 1 | **Q16.** Show a line chart of smartphone units sold per month in 2025. | Line chart | Twelve months, underlying result table, and source SQL. |
| — | **Q17.** What is Amazon India's return window for smartphones? | Original optional question | Not applicable. Skip. |
| — | **Q18.** What is Amazon India's return window for smartphones? Then ask: How does that compare with VoltKart's smartphone return window? | Original optional follow-up | Not applicable. Skip. |
| 1 | **Q19.** Show the result of my first question as a bar chart of the top 5 stores. | Chat switching and original scope | Create Chat 3, then reopen Chat 1. Check five stores and the original 2025 filter. |
| 2 | **Q20.** Summarize what we discussed so far. | Restart persistence | Restart Uvicorn, reopen Chat 2, and show that the earlier document and hybrid answers are present before asking. |

## C. Upload and verify files

1. Extract the original assignment bundle. In **Source library**, click **Choose Files**, select the six files in `tables/`, then click **Upload files**. You can also drag the files into the page.
2. Confirm the UI lists `stores.csv` (8), `customers.csv` (140), `products.csv` (22), `orders.csv` (900), `order_items.csv` (1,329) and `returns.csv` (64). The numbers are row counts.
3. Add the eight files under `documents/` and `DATA_DICTIONARY.md`, then show the 15-file total, the date badges and the original six tables still listed. Q6 uses TXT, Q8 uses PDF, and Q9 uses DOCX.
4. To show a failed upload safely, try a copy of a test CSV with an inconsistent row length. The validation message should appear in the source library.

## D. Demonstrate joins and numerical accuracy

Open **Table schema** and confirm `order_items` is listed. In **SQL** mode, run:

```sql
SELECT COUNT(*) AS joined_line_items
FROM order_items
JOIN orders USING (order_id)
```

The result should be 1,329. Open **Sources and SQL** for the two filenames and executed query. Switch back to **Plain English** for Q1–Q5. Q1 joins orders, line items and stores. Q2 joins those order lines to customers and filters to the store established by Q1. Compare the values with the expected results above.

## E. Demonstrate documents and citations

Ask Q6, Q8 and Q9. Expand each citation to show the filename, date, page or section, and excerpt. Compare Q6 with **What was the Gold members return window in the January 2025 policy?** to see 20 days in that historical version. For a missing-information demonstration, ask **What does the policy say about returns on a Mars delivery?** and inspect the answer for an explicit evidence gap.

## F. Demonstrate memory

Ask Q1 then Q2 in Chat 1. Inspect the follow-up SQL for the previously returned store. A separate optional check after Q2 is **What was the second customer's total spend in that result?** The earlier result lists Ishaan Sharma at INR 609,659.80. Keep any extra checks out of the official evaluation chats until after exporting them.

## G. Demonstrate multiple chats

Create Chat 1 and Chat 2 with distinct first questions. Create an empty Chat 3 and verify it does not display prior messages. Use **Chats** to reopen Chat 1 and ask Q19. Reopen Chat 2 to show its different history. After the restart, use Q20 in Chat 2.

## H. Demonstrate charts

Ask Q15 and Q16 in Chat 1 and Q19 after switching back. Show the chart title, axes, exact values in the result table, and SQL citation. For a separate pie-chart demo, ask **Show a pie chart of total refund amount by region.** The four values should agree with Q5.

## I. Demonstrate downloads

In Chat 1, click **Download PDF**. Open it and show ordered messages, timestamps, cited SQL and embedded charts. In Chat 2, show document filename, date and locator under the relevant answer. For a complete SQL result, **Download Excel** includes the computed result and a **Sources and SQL** worksheet.

## J. Troubleshooting

| Symptom | What to do |
|---|---|
| Backend does not start | Use the project folder and explicit virtual-environment Python command. Read the first terminal error. If port 8000 is busy, stop the existing instance before starting another. |
| Browser page does not load | Confirm Uvicorn is running and use `http://127.0.0.1:8000/`. |
| `no such table: order_items` | Open **Source library** and **Table schema**. Upload the real `order_items.csv` if missing, check for 1,329 rows, then rerun the join above. |
| Model request fails | Confirm the model key is in this folder’s saved `.env`, restart, and try once. Use SQL mode to demonstrate the stored data if a provider is rate limiting. |
| Upload fails | Read the message under the picker. Check format, file size and CSV column consistency. Retry a single file to identify the issue. |
| Database or history unavailable | Use the same project, database path, URL and chat. Confirm the database directory is writable. Leave the existing database intact. |
| PDF button is missing or download fails | Reopen the intended chat. The button appears after a saved turn. Confirm the backend is reachable, then download again. |
