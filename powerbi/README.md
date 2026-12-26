# Build this dashboard in Power BI

Power BI reports can't be generated outside Microsoft's tools, so this folder
gives you everything to build and publish it yourself in ~15 minutes. The data
is the real output of the RFM pipeline — amounts are in **GBP (£)**, the
dataset's native currency.

## Files
| file | role | rows |
|---|---|---|
| `customers.csv` | **fact table** — one row per customer (CustomerID, Recency, Frequency, Monetary, Segment) | 5,867 |
| `segments.csv` | **dimension** — Segment, SegmentOrder (for sorting), Action | 4 |
| `choose_k.csv` | k-selection (k, Inertia, Silhouette) | 7 |

> Everything aggregates from `customers.csv` with measures — nothing is
> pre-summed, which is what you want to show in Power BI.

---

## 1. Load the data
1. **Home → Get data → Text/CSV**, load all three files (`customers`,
   `segments`, `choose_k`).
2. In **Transform data** (Power Query), check column types:
   - `customers`: CustomerID = Whole number (or Text), Recency/Frequency = Whole
     number, **Monetary = Decimal number**, Segment = Text.
   - `choose_k`: k = Whole number, Inertia/Silhouette = Decimal number.
   - Click **Close & Apply**.

## 2. Model it
1. **Model view** → drag `customers[Segment]` onto `segments[Segment]` to make a
   relationship (many-to-one; `segments` is the "one" side).
2. Make the segments sort sensibly: select `segments[Segment]` → **Column tools →
   Sort by column → SegmentOrder**. (Now every chart orders Champions → At Risk →
   New/Promising → Lost instead of alphabetically.)
3. Select `customers[Monetary]` → **Column tools → Format → Currency**, symbol
   **£ English (United Kingdom)**, 0 decimals.

## 3. Measures (DAX)
Right-click `customers` → **New measure** for each. (Keeping them on the fact
table is fine.)

```DAX
Total Customers = DISTINCTCOUNT ( customers[CustomerID] )

Total Revenue = SUM ( customers[Monetary] )

Avg Spend = AVERAGE ( customers[Monetary] )

Avg Recency = AVERAGE ( customers[Recency] )

Avg Frequency = AVERAGE ( customers[Frequency] )

-- share of the grand total, recalculated inside each segment's row/bar
Pct of Customers =
DIVIDE (
    [Total Customers],
    CALCULATE ( [Total Customers], ALL ( segments[Segment] ) )
)

Pct of Revenue =
DIVIDE (
    [Total Revenue],
    CALCULATE ( [Total Revenue], ALL ( segments[Segment] ) )
)

-- a single headline KPI, independent of any segment filter
Champions Revenue Share =
DIVIDE (
    CALCULATE ( [Total Revenue], segments[Segment] = "Champions" ),
    CALCULATE ( [Total Revenue], ALL ( segments[Segment] ) )
)
```

Format `Total Revenue` and `Avg Spend` as **Currency (£, 0 dp)**; `Pct of …` and
`Champions Revenue Share` as **Percentage (1 dp)**.

## 4. Build the visuals
Drop these onto the canvas (Visualizations pane):

| visual | type | fields |
|---|---|---|
| **KPI cards** (×4) | Card | `Total Customers`, `Total Revenue`, `Champions Revenue Share`, and a Card with a text "4 segments (k=4)" |
| **Customer vs revenue share** | Clustered bar chart | Axis = `segments[Segment]`; Values = `Pct of Customers`, `Pct of Revenue` |
| **Average spend by segment** | Bar chart | Axis = `segments[Segment]`; Values = `Avg Spend` |
| **Segment profile** | Matrix | Rows = `segments[Segment]`; Values = `Total Customers`, `Pct of Customers`, `Total Revenue`, `Pct of Revenue`, `Avg Recency`, `Avg Frequency`, `Avg Spend`, and `segments[Action]` (set to "Don't summarize") |
| **Choosing k** | Line chart | Axis = `choose_k[k]`; Values = `choose_k[Silhouette]` |

Title the page "Retail Customer Segmentation — RFM" and add a text box with the
key insight: *Champions are ~20% of customers but ~73% of revenue.*

## 5. Publish & share
1. **Home → Publish** → sign in → pick a workspace. (Needs a free Power BI
   account; sharing a link usually needs **Power BI Pro** or publishing **to web**.)
2. In the Power BI Service: open the report → **Share** for a direct link, or
   **File → Embed report → Publish to web (public)** for an open link you can put
   on a CV. *(Publish-to-web is fully public — fine for this non-sensitive demo.)*

## Sanity-check (your numbers should match)
| measure | expected |
|---|---:|
| Total Customers | **5,867** |
| Total Revenue | **£16,134,319** |
| Champions Revenue Share | **72.7%** |
| Champions — Avg Spend | **£9,828** |
| Lost — % of Customers | **33.3%** |

If these match, the model and measures are wired correctly.
