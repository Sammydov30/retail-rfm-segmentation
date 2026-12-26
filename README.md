# Retail Customer Segmentation — RFM + K-Means

> A UK online retailer treats every customer the same. Split 5,867 customers
> into actionable segments so marketing can spend where it pays.
>
> **Result:** four segments from RFM + K-Means. **"Champions" are 20% of
> customers but 73% of revenue** — a textbook Pareto split that tells marketing
> exactly who to protect and who to only reactivate cheaply.

![segment shares](images/segment_shares.png)

> 📊 **Spreadsheet version:** [`Retail_RFM_Segmentation.xlsx`](Retail_RFM_Segmentation.xlsx)
> — the segment summary (formula-driven KPIs + charts) plus all 5,867 customers,
> ready to open in Excel or upload to Google Sheets.

## Problem
With one marketing message for everyone, budget is wasted on customers who will
never come back and under-spent on the few who drive the revenue. Segmenting by
**Recency, Frequency, Monetary (RFM)** turns one undifferentiated list into a
handful of groups with a clear action each.

## Data
[Online Retail II (UCI)](data/README.md): **~1,067,371 transactions** from a UK
online gift retailer over two years (Dec 2009 – Dec 2011). Too large to commit —
`python -m src.get_data` downloads it from UCI (no account needed). See
[data/README.md](data/README.md).

## Approach
1. **Clean** — drop cancellations (invoices starting `C`), rows with no customer
   id, non-positive quantity/price, and the most extreme 0.1% of line totals.
   *1,067,371 → 804,743 rows (262,628 dropped).*
2. **RFM features** per customer — Recency (days since last order), Frequency
   (distinct invoices), Monetary (total spend). All three are heavily
   right-skewed, so **log1p-transform then standard-scale** before clustering,
   or a handful of whales dominate every distance.
3. **Choose k** — K-Means for k = 2…8, with the **elbow (inertia)** and
   **silhouette** to shortlist, then the *business* picks the useful number.
4. **PCA** — project the clusters to 2-D to see the separation.
5. **Profile → name → act** — mean R/F/M per cluster, named by behaviour, each
   with a recommended marketing action.
6. **Interactive dashboard** — [`src/dashboard.py`](src/dashboard.py) (Streamlit).

## Results

**Choosing k.** Silhouette peaks at k=2 (0.44) and the inertia elbow bends around
k=3–4. The metrics alone would say "2", but two clusters ("spenders" vs
"everyone else") isn't actionable — so we take **k=4**, the smallest k that gives
marketing distinct plays. *(This is the classic lesson: the metrics shortlist, the
business decides.)*

![choosing k](images/choose_k.png)

**The four segments** (k=4):

| segment | recency (days) | frequency | monetary | customers | % customers | % revenue | action |
|---|---:|---:|---:|---:|---:|---:|---|
| **Champions** | 28 | 19.2 | ₦9,828 | 1,194 | 20.4% | **72.7%** | Reward, upsell, ask for referrals |
| **At Risk** | 229 | 5.0 | ₦1,845 | 1,466 | 25.0% | 16.8% | Win-back now before these high-value buyers lapse |
| **New / Promising** | 29 | 3.0 | ₦856 | 1,253 | 21.4% | 6.6% | Onboard well; nudge a 2nd/3rd order |
| **Lost** | 397 | 1.4 | ₦319 | 1,954 | 33.3% | 3.9% | Low-cost reactivation only; don't overspend |

![segments in PCA space](images/segments_pca.png)

**The one-line takeaway:** a fifth of customers (Champions) bring in nearly
three-quarters of revenue, while the largest group by headcount (Lost, a third of
customers) contributes under 4%. Spend retention budget protecting Champions and
winning back the At-Risk high-spenders; spend almost nothing chasing the Lost.

## Run it
```bash
pip install -r requirements.txt
python -m src.get_data        # download the dataset from UCI (~45 MB, once)
python -m src.segment         # clean -> RFM -> choose k -> cluster -> profile, saves plots
pytest -q                     # cleaning + RFM tests on synthetic data (no download)

# optional interactive dashboard
pip install -r requirements-dashboard.txt
streamlit run src/dashboard.py
```

## Interview notes
- **Why log-transform RFM?** Frequency and Monetary are extremely right-skewed; on
  raw values K-Means' Euclidean distance is dominated by a few huge spenders and
  every cluster collapses onto them. log1p + scaling gives each dimension a fair
  say.
- **Why k=4 when silhouette says 2?** Silhouette measures geometric separation,
  not business value. Two clusters aren't actionable; four map to distinct
  marketing plays. The metric shortlists, the business decides.
- **How did I name clusters without peeking at an answer?** Purely from each
  cluster's mean R/F/M: recent + high-value = Champions, lapsed + high-value =
  At Risk, recent + low-value = New, lapsed + low-value = Lost.
- **How would this run in production?** Recompute RFM on a schedule (e.g. monthly),
  re-fit or re-score, and feed segment membership to the CRM so each group gets its
  campaign automatically.

## Limitations & next steps
- **Snapshot segmentation** — segments are as of the last order date; they drift,
  so re-score on a schedule.
- **K-Means assumes round clusters** — fine here, but DBSCAN or a Gaussian mixture
  might capture odd-shaped groups better; worth comparing.
- **No CLV model yet** — segments say *who*; pairing them with a predicted lifetime
  value would say *how much* to spend on each, which is the natural follow-on.
