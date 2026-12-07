# VoltKart manual testing guide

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


## Run the prompts

Upload the files in the [file upload guide](FILE_UPLOAD_TESTING_GUIDE.md). Use **Plain English**. Click **Chats → New chat**, then **Rename**. Copy the text inside each box.

### Chat 1 – Tables and Charts

Ask Q2 immediately after Q1, in the same chat, without supplying a store name.

**Q1**

```text
Which store had the highest revenue in 2025, and who manages it?
```

**Q2**

```text
Who were the top 3 customers by spend at that store in 2025?
```

**Q3**

```text
Which product was returned most often, and what is its most common return reason?
```

**Q4**

```text
How many Platinum customers whose home city is Bengaluru bought a laptop in Q1 2026? Name them.
```

**Q5**

```text
What is the total refund amount by region?
```

**Q15**

```text
Show a bar chart of total revenue by product category for 2025.
```

**Q16**

```text
Show a line chart of smartphone units sold per month in 2025.
```

### Chat 2 – Documents and Hybrid

Keep Q6–Q14 in this second chat.

**Q6**

```text
What is the return window for Gold members?
```

**Q7**

```text
How many business days does a refund take?
```

**Q8**

```text
How soon must a customer report a product damaged on delivery?
```

**Q9**

```text
Are opened earbuds returnable?
```

**Q10**

```text
What is the location, work mode and salary range for the Machine Learning Engineer role?
```

**Q11**

```text
Who does the Machine Learning Engineer report to?
```

**Q12**

```text
How much does VoltCare cost, and is there a limit on the number of claims?
```

**Q13**

```text
Kavya Kapoor wants to return the phone from order O00174, 12 days after delivery. Is that allowed, and would a restocking fee apply if it were within the window?
```

**Q14**

```text
The store operations notice says one store was closed in December 2025. Does the order data agree with that?
```

### Switch back to Chat 1

Create an empty Chat 3 – Multiple Chat Testing, verify it has no previous answers, then reopen Chat 1.

**Q19**

```text
Show the result of my first question as a bar chart of the top 5 stores.
```

### Restart and reopen Chat 2

Stop Uvicorn with Ctrl+C in the terminal you started it from, run the same startup command, reload the same URL and open Chat 2. Confirm its nine previous answers are visible first.

**Q20**

```text
Summarize what we discussed so far.
```

Q17 and Q18 are **not applicable**. Web Search: Not implemented.

## Expected results and evidence

| Question | Feature | Expected source | Expected behavior and what to verify |
|---|---|---|---|
| Q1 | Joins and totals | orders, order_items, stores | VoltKart Connaught Place, Vikram Sethi, INR 5,839,148.75. Open Sources and SQL. |
| Q2 | Follow-up memory | orders, order_items, customers and Q1 | Aarav Kulkarni 815,723.40, Ishaan Sharma 609,659.80, Varun Mishra 437,761.95 INR. Ask immediately after Q1 without repeating the store. |
| Q3 | Two-stage aggregation | returns, order_items, products | Nexora X12 Pro, Not as described. |
| Q4 | Unique people and filters | customers, orders, order_items, products | One qualifying customer, Kabir Kapoor. |
| Q5 | Four-table join | returns, order_items, orders, stores | East 329,242.20, North 141,624.95, South 916,002.70, West 569,024.40 INR. |
| Q6 | Latest policy | 2025-09-01 Return Policy TXT, §1 | 30 days, September 2025 policy, section 1. |
| Q7 | Policy retrieval | 2025-09-01 Return Policy TXT, §3 | Five business days, September 2025 policy, section 3. |
| Q8 | Older-only PDF evidence | 2024-04-01 Return Policy PDF, p. 1 | 48 hours, April 2024 policy, page 1. |
| Q9 | Older-only DOCX evidence | 2025-01-15 Return Policy DOCX, §5 | Ineligible, January 2025 policy, section 5. |
| Q10 | Newer job description | 2025-10-20 job description PDF, p. 1 | Bengaluru or Hyderabad, hybrid, INR 16–24 LPA. |
| Q11 | Older-only job detail | 2025-03-10 job description DOCX, Key Details | Ananya Rao, Head of Data Science. |
| Q12 | Facts from two dated versions | 2026-02-01 warranty Price and 2024-07-01 Claims | 10% for one year, 18% for two years. The July 2024 terms state two claims per product per year. |
| Q13 | Hybrid policy and data | orders, customers, order_items, products and September Return Policy §§1–2 | Outside the seven-day limit. Platinum fee waiver applies if within the window. Show both citation types. |
| Q14 | Hybrid comparison | orders, stores and Operations Notice PDF p. 1 | Three delivered in-store orders contradict the closure. Six online orders appear separately. |
| Q15 | Bar chart | orders, order_items, products | INR totals: Laptops 11,152,212.55, Smartphones 10,477,358.05, Televisions 3,211,720.10, Audio 2,941,398.10, Wearables 1,771,286.65, Accessories 504,780.40. Check bars and source SQL. |
| Q16 | Line chart | orders, order_items, products | Jan–Dec units: 16, 23, 19, 16, 23, 16, 19, 20, 23, 18, 21, 20. Check chronological order and source SQL. |
| Q17 | Original optional question | N/A | Not applicable. Skip. |
| Q18 | Original optional follow-up | N/A | Not applicable. Skip. |
| Q19 | Chat switching and original scope | Q1 executed scope, orders, order_items, stores | Ranked revenue in INR: Connaught Place 5,839,148.75, Hitech City 4,901,100.90, Salt Lake 4,800,883.05, Andheri 4,343,333.95, Anna Nagar 3,724,744.55. Check the original 2025 filter. |
| Q20 | Restart persistence | Saved Chat 2 turns and their original citations | Restart Uvicorn, reopen Chat 2, and show that the earlier document and hybrid answers are present before asking. |

## Spot common failures

- A failed join displays an error or omits required CSVs under **Sources and SQL**. Check the six aliases and rerun the 1,329-row join in the upload guide.
- A wrong number differs from the table above. Check date and status filters, join keys and duplicate handling. Compare chart values with the underlying table and cite the SQL.
- An incorrect document version has the wrong date or section. Expand the citation and compare its excerpt with the underlying file. Older-only facts should show the older date.
- A factual answer without **Sources and SQL** or an expandable document citation is missing evidence. Ask **What is Amazon India’s return window for smartphones?** in a separate scratch chat to check that unsupported source coverage is acknowledged.
- If Q2 asks you to repeat the store or Q19 uses the wrong context, confirm you are in Chat 1. If history is missing after restart, check the project directory, database path and selected chat.
- Click **Download PDF** in both scored chats and reopen each file. Check message order, timestamps, citations and chart pages. Use **Download Excel** after a complete SQL result to check numeric values and the **Sources and SQL** worksheet.

For the remaining interview details, see the [interview guide](INTERVIEW_TESTING_GUIDE.md) and [verification report](FINAL_VERIFICATION_REPORT.md).
