"""
Customer Segmentation — RFM Analysis
Author  : Unnati Prakash
Context : Segments SaaS app users using RFM (Recency, Frequency, Monetary) scoring
          to power targeted HubSpot lifecycle flows and reduce churn.

RFM Segments → mapped to email lifecycle campaigns:
  Champions       → Upsell / referral campaigns
  Loyal           → Retention + feature adoption
  At Risk         → Re-engagement / win-back
  Lost            → Final win-back or sunset

Libraries: pandas, matplotlib, seaborn
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta


# ── Sample Data ───────────────────────────────────────────────

def generate_user_data(n_users: int = 1000) -> pd.DataFrame:
    """
    Simulates a CRM/HubSpot user export with engagement history.
    Replace with: pd.read_csv('crm_export.csv')
    """
    np.random.seed(21)
    today = datetime(2025, 4, 30)

    user_ids     = range(1001, 1001 + n_users)
    last_active  = [today - timedelta(days=int(np.random.exponential(scale=25))) for _ in user_ids]
    sessions     = np.random.negative_binomial(n=5, p=0.4, size=n_users)
    revenue      = np.random.lognormal(mean=7.5, sigma=1.2, size=n_users).round(2)
    plan         = np.random.choice(["free", "starter", "pro", "enterprise"],
                                    size=n_users, p=[0.5, 0.25, 0.18, 0.07])

    df = pd.DataFrame({
        "user_id":     user_ids,
        "last_active": last_active,
        "sessions_30d": sessions,
        "revenue_inr":  revenue,
        "plan":         plan,
    })
    df.loc[df["plan"] == "free", "revenue_inr"] = 0
    return df


# ── RFM Scoring ───────────────────────────────────────────────

def compute_rfm(df: pd.DataFrame, snapshot_date: datetime) -> pd.DataFrame:
    """
    Computes RFM scores and assigns each user to a named segment.

    R (Recency)   — days since last active  (lower = better)
    F (Frequency) — sessions in last 30 days (higher = better)
    M (Monetary)  — total revenue generated  (higher = better)
    """
    df = df.copy()
    df["recency_days"] = (snapshot_date - pd.to_datetime(df["last_active"])).dt.days

    # Score 1–4 using quartiles (4 = best)
    df["R"] = pd.qcut(df["recency_days"],  q=4, labels=[4, 3, 2, 1]).astype(int)
    df["F"] = pd.qcut(df["sessions_30d"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    df["M"] = pd.qcut(df["revenue_inr"].rank(method="first"),  q=4, labels=[1, 2, 3, 4]).astype(int)

    df["rfm_score"] = df["R"] + df["F"] + df["M"]

    # Named segments
    def label(row):
        r, f, m = row["R"], row["F"], row["M"]
        if r >= 4 and f >= 4 and m >= 4:            return "Champion"
        if r >= 3 and f >= 3:                        return "Loyal"
        if r >= 3 and f <= 2:                        return "Potential Loyalist"
        if r == 4 and f <= 2:                        return "New User"
        if r <= 2 and f >= 3:                        return "At Risk"
        if r == 1 and f >= 4:                        return "Cannot Lose"
        if r <= 2 and f <= 2 and m >= 3:             return "Hibernating (High Value)"
        return "Lost"

    df["segment"] = df.apply(label, axis=1)
    return df


# ── Analysis Functions ────────────────────────────────────────

def segment_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summary stats per segment — used to size HubSpot lists."""
    return (
        df.groupby("segment")
        .agg(
            users         = ("user_id",      "count"),
            avg_recency   = ("recency_days", "mean"),
            avg_sessions  = ("sessions_30d", "mean"),
            avg_revenue   = ("revenue_inr",  "mean"),
            total_revenue = ("revenue_inr",  "sum"),
        )
        .round(2)
        .sort_values("total_revenue", ascending=False)
        .reset_index()
    )


def campaign_recommendation(segment: str) -> str:
    """Returns the recommended email campaign for each RFM segment."""
    mapping = {
        "Champion":                  "Referral program invite + loyalty reward",
        "Loyal":                     "Feature adoption tips + upsell to Pro",
        "Potential Loyalist":        "Onboarding drip + engagement nudge",
        "New User":                  "Welcome series + quick-win activation",
        "At Risk":                   "Re-engagement: 'We miss you' + incentive",
        "Cannot Lose":               "VIP win-back offer + personal outreach",
        "Hibernating (High Value)":  "Reactivation campaign + product update",
        "Lost":                      "Final win-back or sunset unsubscribe",
    }
    return mapping.get(segment, "Generic newsletter")


# ── Visualizations ────────────────────────────────────────────

def plot_segment_distribution(df: pd.DataFrame) -> None:
    """Pie chart of user distribution across RFM segments."""
    counts = df["segment"].value_counts()
    colors = sns.color_palette("Blues_r", n_colors=len(counts))

    fig, ax = plt.subplots(figsize=(9, 6))
    wedges, texts, autotexts = ax.pie(
        counts, labels=counts.index, autopct="%1.1f%%",
        colors=colors, startangle=140, pctdistance=0.82,
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Customer Segmentation — RFM Distribution", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig("rfm_segment_distribution.png", dpi=150, bbox_inches="tight")
    plt.show()


def plot_rfm_heatmap(df: pd.DataFrame) -> None:
    """Heatmap: avg revenue by R-score and F-score."""
    pivot = df.pivot_table(values="revenue_inr", index="R", columns="F", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlGnBu", linewidths=0.5, ax=ax,
                cbar_kws={"label": "Avg Revenue (INR)"})
    ax.set_title("Avg Revenue by Recency (R) × Frequency (F)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Frequency Score")
    ax.set_ylabel("Recency Score")
    plt.tight_layout()
    plt.savefig("rfm_heatmap.png", dpi=150, bbox_inches="tight")
    plt.show()


def plot_segment_revenue(summary: pd.DataFrame) -> None:
    """Horizontal bar — total revenue contribution per segment."""
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = ["#016fd0" if s in ("Champion", "Loyal") else "#aac8f0" for s in summary["segment"]]
    bars = ax.barh(summary["segment"], summary["total_revenue"] / 1000,
                   color=colors, edgecolor="white")
    for bar, val in zip(bars, summary["total_revenue"] / 1000):
        ax.text(val + 5, bar.get_y() + bar.get_height() / 2,
                f"₹{val:.0f}K", va="center", fontsize=9)
    ax.set_xlabel("Total Revenue (₹ thousands)")
    ax.set_title("Revenue Contribution by Customer Segment", fontsize=14, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig("segment_revenue.png", dpi=150, bbox_inches="tight")
    plt.show()


# ── Export ────────────────────────────────────────────────────

def export_hubspot_ready(df: pd.DataFrame) -> None:
    """
    Exports a HubSpot-import-ready CSV with segment labels and campaign recommendations.
    Upload to HubSpot → Contacts → Import to auto-tag each contact.
    """
    out = df[["user_id", "plan", "recency_days", "sessions_30d",
              "revenue_inr", "R", "F", "M", "rfm_score", "segment"]].copy()
    out["recommended_campaign"] = out["segment"].map(campaign_recommendation)
    out.to_csv("rfm_hubspot_import.csv", index=False)
    print("  Exported → rfm_hubspot_import.csv  (ready for HubSpot list import)")


# ── Main ──────────────────────────────────────────────────────

if __name__ == "__main__":
    snapshot = datetime(2025, 4, 30)

    print("Running RFM segmentation...")
    df  = generate_user_data(n_users=1000)
    df  = compute_rfm(df, snapshot_date=snapshot)

    summary = segment_summary(df)

    print("\n── Segment Summary ─────────────────────────────")
    print(summary.to_string(index=False))

    print("\n── Campaign Recommendations ────────────────────")
    for seg in summary["segment"]:
        print(f"  {seg:<28} →  {campaign_recommendation(seg)}")

    print("\n── Generating charts... ────────────────────────")
    plot_segment_distribution(df)
    plot_rfm_heatmap(df)
    plot_segment_revenue(summary)

    print("\n── Exporting HubSpot CSV... ────────────────────")
    export_hubspot_ready(df)

    print("\nDone.")
