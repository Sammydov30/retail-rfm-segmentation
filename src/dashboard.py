"""Streamlit dashboard for the RFM segments.

    pip install streamlit
    streamlit run src/dashboard.py

Reads the data via src.rfm / src.segment, so it shows the same segments the
analysis produces. Needs data/online_retail_II.xlsx (run `python -m src.get_data`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

from src.rfm import load_raw, clean, build_rfm, log_scale_features
from src.segment import profile_segments, choose_k


@st.cache_data(show_spinner="Loading + cleaning transactions...")
def _prepare():
    rfm = build_rfm(clean(load_raw()))
    X = StandardScaler().fit_transform(log_scale_features(rfm))
    board = choose_k(X)
    return rfm, X, board


def run():
    st.set_page_config(page_title="Retail RFM Segments", layout="wide")
    st.title("Customer Segmentation — RFM + K-Means")

    rfm, X, board = _prepare()
    k = st.sidebar.slider("Number of segments (k)", 3, 6, 4)
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = km.fit_predict(X)
    prof = profile_segments(rfm, labels)

    c1, c2, c3 = st.columns(3)
    c1.metric("Customers", f"{len(rfm):,}")
    champ = prof[prof["segment"] == "Champions"]
    if len(champ):
        c2.metric("Champions revenue share",
                  f"{champ['revenue_share'].iloc[0]*100:.0f}%")
    c3.metric("Total revenue", f"{rfm['Monetary'].sum():,.0f}")

    st.subheader("Segment profile")
    st.dataframe(
        prof[["segment", "Recency", "Frequency", "Monetary",
              "n_customers", "customer_share", "revenue_share", "action"]]
        .round({"Recency": 0, "Frequency": 1, "Monetary": 0,
                "customer_share": 3, "revenue_share": 3}),
        use_container_width=True,
    )

    st.subheader("Revenue vs customer share")
    st.bar_chart(prof.set_index("segment")[["customer_share", "revenue_share"]])

    st.subheader("Choosing k")
    st.line_chart(board[["silhouette"]])
    st.caption("Silhouette shortlists k; the business picks the actionable number "
               "(4: Champions / At Risk / New / Lost).")


if __name__ == "__main__":
    run()
