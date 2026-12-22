# Data — Online Retail II

This project uses the **Online Retail II** dataset from the UCI Machine Learning
Repository: ~1,067,371 transactions from a UK-based online gift retailer,
December 2009 – December 2011.

- **Source:** https://archive.ics.uci.edu/dataset/502/online+retail+ii
- **File:** `online_retail_II.xlsx` (~45 MB, two sheets: *Year 2009-2010* and
  *Year 2010-2011*)

The file is **not committed** (too large for git — see the portfolio note
"don't commit big data"). Download it with one command, no account needed:

```bash
python -m src.get_data      # fetches + extracts data/online_retail_II.xlsx from UCI
```

Columns: `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`,
`Price`, `Customer ID`, `Country`.

Cleaning applied in [`src/rfm.py`](../src/rfm.py): drop cancellations
(invoices starting `C`), rows with no `Customer ID`, non-positive quantity/price,
and the most extreme 0.1% of line totals.
