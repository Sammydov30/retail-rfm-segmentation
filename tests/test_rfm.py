"""Cleaning + RFM tests on a tiny synthetic frame (no 1M-row file needed)."""
import numpy as np
import pandas as pd
import pytest

from src.rfm import clean, build_rfm, log_scale_features
from src.segment import choose_k, profile_segments, name_segments


def _toy():
    return pd.DataFrame({
        "Invoice": ["1", "2", "C3", "4", "5", "6"],
        "StockCode": ["A", "B", "A", "C", "D", "E"],
        "Description": ["a", "b", "a", "c", "d", "e"],
        "Quantity": [2, 5, 3, -1, 4, 1],          # row 4 is a return
        "InvoiceDate": pd.to_datetime([
            "2011-01-01", "2011-02-01", "2011-02-01",
            "2011-03-01", "2011-03-15", "2011-04-01"]),
        "Price": [10.0, 2.0, 10.0, 5.0, 0.0, 3.0],  # row 5 has price 0
        "Customer ID": [100, 100, 100, 200, 300, np.nan],  # row 6 missing id
        "Country": ["UK"] * 6,
    })


def test_clean_drops_cancellations_returns_missing_and_zero_price():
    out = clean(_toy())
    assert (~out["Invoice"].str.startswith("C")).all()   # no cancellations
    assert (out["Quantity"] > 0).all()                   # no returns
    assert (out["Price"] > 0).all()                      # no zero-price
    assert out["Customer ID"].notna().all()              # no missing ids
    # only invoices 1, 2 survive cleanly (3=cancel, 4=return, 5=price0, 6=no id)
    assert set(out["Invoice"]) == {"1", "2"}


def test_clean_adds_line_total():
    out = clean(_toy())
    assert "LineTotal" in out.columns
    assert (out["LineTotal"] == out["Quantity"] * out["Price"]).all()


def test_build_rfm_values():
    out = clean(_toy())
    rfm = build_rfm(out)
    # customer 100 bought on 2 invoices (1 and 2); most recent 2011-02-01
    assert rfm.loc[100, "Frequency"] == 2
    assert rfm.loc[100, "Monetary"] == pytest.approx(2 * 10 + 5 * 2)
    assert (rfm["Recency"] >= 0).all()


def test_log_scale_reduces_skew():
    rfm = pd.DataFrame({"Recency": [1, 10, 100],
                        "Frequency": [1, 5, 500],
                        "Monetary": [1.0, 50.0, 5000.0]})
    logged = log_scale_features(rfm)
    assert logged["Monetary"].skew() < rfm["Monetary"].skew()


def test_choose_k_shape():
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(0, 0.3, (60, 3)),
                   rng.normal(4, 0.3, (60, 3))])
    board = choose_k(X, k_range=range(2, 5))
    assert list(board.index) == [2, 3, 4]
    assert board.loc[2, "silhouette"] > 0.5  # two clean blobs separate well


def test_segment_names_unique_and_faithful():
    # 4 clusters: champions / at-risk / new / lost by construction
    prof_input = pd.DataFrame({
        "Recency": [20, 200, 25, 400],
        "Frequency": [20, 5, 3, 1],
        "Monetary": [9000, 1800, 800, 300],
    }, index=[0, 1, 2, 3])
    names = name_segments(prof_input)
    assert len(set(names.values())) == 4            # no duplicate labels
    assert names[0] == "Champions"                  # recent + high value
    assert names[3] == "Lost"                       # lapsed + low value
    assert names[1] == "At Risk"                    # lapsed + high value
    assert names[2] == "New / Promising"            # recent + low value
