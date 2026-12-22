"""Scale -> choose k (elbow + silhouette) -> K-Means -> PCA -> profile -> name.

Run as a module to reproduce the full segmentation and save all plots:
    python -m src.segment
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA

from src.rfm import load_raw, clean, build_rfm, log_scale_features

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"


def choose_k(X: np.ndarray, k_range=range(2, 9), seed=42) -> pd.DataFrame:
    """Inertia (elbow) + silhouette for each k."""
    rows = []
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed)
        labels = km.fit_predict(X)
        rows.append({
            "k": k,
            "inertia": km.inertia_,
            "silhouette": silhouette_score(X, labels),
        })
    return pd.DataFrame(rows).set_index("k")


def name_segments(profile: pd.DataFrame) -> dict[int, str]:
    """Assign faithful business names from each cluster's mean R/F/M.

    Names must match a cluster's actual behaviour, not just a single score —
    a *recent* low-value buyer is "New / Promising", a *lapsed* high-value buyer
    is "At Risk". For the standard k=4 we use an explicit recency x value 2x2;
    for other k we fall back to a value ranking.
    """
    value = profile["Frequency"].rank() + profile["Monetary"].rank()  # high = good
    recent = profile["Recency"].rank(ascending=False)  # high rank = more recent

    if len(profile) == 4:
        rec_median = profile["Recency"].median()
        is_recent = profile["Recency"] <= rec_median
        val_median = value.median()
        is_highval = value >= val_median
        names = {}
        for cl in profile.index:
            if is_recent[cl] and is_highval[cl]:
                names[cl] = "Champions"
            elif is_recent[cl] and not is_highval[cl]:
                names[cl] = "New / Promising"
            elif (not is_recent[cl]) and is_highval[cl]:
                names[cl] = "At Risk"
            else:
                names[cl] = "Lost"
        # guarantee uniqueness (ties can double up a label): fix by value order
        if len(set(names.values())) < 4:
            order = value.sort_values(ascending=False).index
            fallback = ["Champions", "At Risk", "New / Promising", "Lost"]
            names = {cl: fallback[i] for i, cl in enumerate(order)}
        return names

    # generic fallback: rank by overall value, best first
    order = value.sort_values(ascending=False).index
    pool = ["Champions", "Loyal", "New / Promising", "At Risk", "Lost",
            "Dormant", "Hibernating"]
    return {cl: pool[i] for i, cl in enumerate(order)}


ACTIONS = {
    "Champions": "Reward and upsell; ask for referrals and reviews.",
    "Loyal": "Nurture with loyalty perks; grow basket size.",
    "New / Promising": "Onboard well; nudge a second and third order.",
    "At Risk": "Win-back now; targeted offer before these high-value buyers lapse.",
    "Lost": "Low-cost reactivation only; don't overspend.",
    "Dormant": "Occasional low-cost reactivation.",
    "Hibernating": "Occasional low-cost reactivation.",
}


def profile_segments(rfm: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    rfm = rfm.copy()
    rfm["cluster"] = labels
    prof = rfm.groupby("cluster").agg(
        Recency=("Recency", "mean"),
        Frequency=("Frequency", "mean"),
        Monetary=("Monetary", "mean"),
        n_customers=("Monetary", "size"),
        revenue=("Monetary", "sum"),
    )
    prof["revenue_share"] = prof["revenue"] / prof["revenue"].sum()
    prof["customer_share"] = prof["n_customers"] / prof["n_customers"].sum()
    names = name_segments(prof)
    prof["segment"] = prof.index.map(names)
    prof["action"] = prof["segment"].map(ACTIONS)
    return prof.sort_values("revenue", ascending=False)


def main(k: int = 4) -> dict:
    IMAGES.mkdir(exist_ok=True)
    print("Loading + cleaning transactions (reads the 1M-row xlsx)...")
    raw = load_raw()
    clean_df = clean(raw)
    print(f"  raw rows: {len(raw):,}  ->  clean rows: {len(clean_df):,}  "
          f"({len(raw)-len(clean_df):,} dropped)")

    rfm = build_rfm(clean_df)
    print(f"  customers: {len(rfm):,}")
    print("  RFM summary:\n", rfm.describe().round(1).to_string())

    Xlog = log_scale_features(rfm)
    X = StandardScaler().fit_transform(Xlog)

    board = choose_k(X)
    print("\nChoosing k (elbow + silhouette):\n", board.round(4).to_string())
    _plot_choose_k(board)

    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = km.fit_predict(X)
    prof = profile_segments(rfm, labels)
    print(f"\nSegment profile (k={k}):")
    print(prof[["segment", "Recency", "Frequency", "Monetary",
                "n_customers", "customer_share", "revenue_share", "action"]]
          .round({"Recency": 0, "Frequency": 1, "Monetary": 0,
                  "customer_share": 3, "revenue_share": 3}).to_string(index=False))

    _plot_pca(X, labels, prof, km)
    _plot_profile(prof)

    champions = prof[prof["segment"] == "Champions"].iloc[0]
    print(f"\nHeadline: Champions are {champions['customer_share']*100:.1f}% of "
          f"customers but {champions['revenue_share']*100:.1f}% of revenue.")
    return {"board": board, "profile": prof, "n_customers": len(rfm),
            "rows_clean": len(clean_df), "rows_raw": len(raw)}


def _plot_choose_k(board: pd.DataFrame):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    a1.plot(board.index, board["inertia"], "o-", color="#4C78A8")
    a1.set(title="Elbow (inertia)", xlabel="k", ylabel="inertia")
    a2.plot(board.index, board["silhouette"], "o-", color="#F58518")
    a2.set(title="Silhouette", xlabel="k", ylabel="score")
    fig.tight_layout()
    fig.savefig(IMAGES / "choose_k.png", dpi=110)
    plt.close(fig)


def _plot_pca(X, labels, prof, km):
    pca = PCA(n_components=2, random_state=42)
    pcs = pca.fit_transform(X)
    names = prof["segment"].to_dict()
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for cl in sorted(set(labels)):
        mask = labels == cl
        ax.scatter(pcs[mask, 0], pcs[mask, 1], s=6, alpha=0.3,
                   label=f"{names.get(cl, cl)}")
    ax.set(title=f"Customer segments in PCA space "
                 f"({pca.explained_variance_ratio_.sum()*100:.0f}% variance)",
           xlabel="PC1", ylabel="PC2")
    leg = ax.legend(markerscale=3, framealpha=0.9)
    for lh in leg.legend_handles:
        lh.set_alpha(1)
    fig.tight_layout()
    fig.savefig(IMAGES / "segments_pca.png", dpi=110)
    plt.close(fig)


def _plot_profile(prof: pd.DataFrame):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
    p = prof.set_index("segment")
    p["customer_share"].mul(100).plot.bar(ax=a1, color="#9ECAE9")
    a1.set(title="Share of customers (%)", xlabel="")
    p["revenue_share"].mul(100).plot.bar(ax=a2, color="#F58518")
    a2.set(title="Share of revenue (%)", xlabel="")
    for ax in (a1, a2):
        ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(IMAGES / "segment_shares.png", dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
