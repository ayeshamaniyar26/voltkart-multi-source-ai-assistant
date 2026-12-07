# File upload testing guide

Use the extracted assignment bundle at `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle`. Upload the six CSVs, eight documents and `DATA_DICTIONARY.md` for **15 files**.

## Tables

| File | Exact folder | Rows | Purpose |
|---|---|---:|---|
| `stores.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 8 | Store locations, regions and managers |
| `customers.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 140 | Customer names, home cities and tiers |
| `products.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 22 | Product names and categories |
| `orders.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 900 | Order dates, customer/store keys, channel and status |
| `order_items.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 1,329 | Order and product links, quantities, unit prices and discounts |
| `returns.csv` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\tables` | 64 | Line-item refunds and return reasons |

## Dated documents

Upload all eight versions. Several tests depend on an older-only section, while others use the latest conflicting version.

| Document family | Exact filename | Exact folder |
|---|---|---|
| Return & Refund Policy | `VoltKart_Return_Policy_2024-04-01.pdf` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| Return & Refund Policy | `VoltKart_Return_Policy_2025-01-15.docx` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| Return & Refund Policy | `VoltKart_Return_Policy_2025-09-01.txt` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| Machine Learning Engineer job description | `JD_ML_Engineer_2025-03-10.docx` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| Machine Learning Engineer job description | `JD_ML_Engineer_2025-10-20.pdf` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| VoltCare extended warranty | `VoltKart_Warranty_Terms_2024-07-01.txt` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| VoltCare extended warranty | `VoltKart_Warranty_Terms_2026-02-01.docx` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |
| Store Operations Notice | `VoltKart_Store_Operations_Notice_2025-11-05.pdf` | `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\documents` |

Also upload `D:\CODEMONK\ml_intern_assignment\assignment\VoltKart_Sample_Bundle\DATA_DICTIONARY.md`. It explains the join keys and business calculations.

## Upload and check

1. Open [VoltKart](http://127.0.0.1:8000/) and click **Sources** to reach **Source library**.
2. Click **Choose Files**, select all six CSVs together, then click **Upload files**. Individual uploads also work and upload order does not matter. Wait for the success or per-file error message.
3. Compare the **Tables** list and row counts with the table above. If a file is already listed, reuse it. Open **Table schema** to confirm the `order_items` alias.
4. Upload the eight documents in another selection and then upload the dictionary from the bundle root. Confirm the total reaches 15 and the file list shows the expected dates.
5. In **SQL** mode, run the query below. Expect **1,329** and open **Sources and SQL**.
6. In **Plain English**, ask **What is the return window for Gold members?** Expect 30 days from September 2025. Ask **What was the Gold members return window in the January 2025 policy?** Expect 20 days with the January citation.
7. To add files later, use the same picker or **Attach files**. Existing files stay available.

```sql
SELECT COUNT(*) AS joined_line_items
FROM order_items JOIN orders USING (order_id)
```

Use the [manual testing guide](MANUAL_TESTING_GUIDE.md) for the full prompt sequence.
