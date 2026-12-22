"""Load + clean the Online Retail II transactions and build RFM features.

Pure, testable functions: `clean()` and `build_rfm()` both take and return
DataFrames, so the cleaning rules can be unit-tested on a tiny synthetic frame
without the 1M-row file.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
XLSX = DATA_DIR / "online_retail_II.xlsx"

COLUMNS = ["Invoice", "StockCode", "Description", "Quantity",
           "InvoiceDate", "Price", "Customer ID", "Country"]


def load_raw(path: Path | str = XLSX) -> pd.DataFrame:
    """Read both year sheets and concatenate into one transaction table."""
    sheets = pd.read_excel(path, sheet_name=None)  # dict of all sheets
    df = pd.concat(sheets.values(), ignore_index=True)
    df["Invoice"] = df["Invoice"].astype(str)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the standard Online Retail cleaning rules.

    * drop cancellations (Invoice starting with 'C')
    * drop rows with no Customer ID (can't attribute to a customer)
    * drop non-positive Quantity and Price
    * drop the most extreme 0.1% of line totals as outliers
    """
    out = df.copy()
    out["Invoice"] = out["Invoice"].astype(str)
    out = out[~out["Invoice"].str.startswith("C")]
    out = out[out["Customer ID"].notna()]
    out = out[(out["Quantity"] > 0) & (out["Price"] > 0)]
    out["LineTotal"] = out["Quantity"] * out["Price"]
    # Trim the most extreme 0.1% of line totals — but only when the sample is
    # large enough for that to mean more than "drop the single biggest row".
    if len(out) >= 1000:
        cap = out["LineTotal"].quantile(0.999)
        out = out[out["LineTotal"] <= cap]
    out["Customer ID"] = out["Customer ID"].astype(int)
    return out.reset_index(drop=True)


def build_rfm(df: pd.DataFrame, snapshot=None) -> pd.DataFrame:
    """Recency / Frequency / Monetary per customer.

    Recency  = days since last purchase (relative to snapshot, lower = better)
    Frequency = number of distinct invoices
    Monetary = total spend
    """
    if "LineTotal" not in df.columns:
        df = df.assign(LineTotal=df["Quantity"] * df["Price"])
    if snapshot is None:
        snapshot = df["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = df.groupby("Customer ID").agg(
        Recency=("InvoiceDate", lambda s: (snapshot - s.max()).days),
        Frequency=("Invoice", "nunique"),
        Monetary=("LineTotal", "sum"),
    )
    rfm = rfm[rfm["Monetary"] > 0]
    return rfm


def log_scale_features(rfm: pd.DataFrame) -> pd.DataFrame:
    """Log-transform the skewed RFM columns (log1p) ready for scaling.

    Frequency and Monetary are heavily right-skewed; Recency less so but still
    helped by log1p. K-Means on raw values would be dominated by a few whales.
    """
    return pd.DataFrame({
        "Recency": np.log1p(rfm["Recency"]),
        "Frequency": np.log1p(rfm["Frequency"]),
        "Monetary": np.log1p(rfm["Monetary"]),
    }, index=rfm.index)
