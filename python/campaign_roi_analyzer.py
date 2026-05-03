"""
Paid Campaign ROI & ROAS Analyzer
Author  : Unnati Prakash
Context : Analyzes Google Ads + Meta Ads performance data exported from
          respective platforms. Calculates ROAS, CPA, CTR trends, and
          generates a Looker-Studio-ready CSV summary.

Libraries: pandas, matplotlib, seaborn
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from datetime import datetime, timedelta


# ── Sample Data Generator ─────────────────────────────────────

def generate_campaign_data() -> pd.DataFrame:
    """
    Simulates a 90-day export from Google Ads + Meta Ads Manager.
    Replace with: pd.read_csv('google_ads_export.csv') or Meta export.
    """
    np.random.seed(7)
    days = 90
    channels = ["Google Search", "Google Display", "Google PMax", "Meta Ads", "LinkedIn"]

    records = []
    start = datetime(2025, 2, 1)

    for channel in channels:
        base_spend  = {"Google Search": 120000, "Google Display": 60000,
                       "Google PMax": 90000, "Meta Ads": 80000, "LinkedIn": 50000}[channel]
        base_roas   = {"Google Search": 3.8, "Google Display": 2.1,
                       "Google PMax": 3.2, "Meta Ads": 3.0, "LinkedIn": 1.8}[channel]
        base_ctr    = {"Google Search": 0.05, "Google Display": 0.008,
                       "Google PMax": 0.04, "Meta Ads": 0.025, "LinkedIn": 0.012}[channel]

        for d in range(days):
            date     = start + timedelta(days=d)
            spend    = base_spend / 30 * np.random.uniform(0.8, 1.2)
            roas     = base_roas * np.random.uniform(0.85, 1.15)
            revenue  = spend * roas
            impressions = int(spend / 0.05 * np.random.uniform(0.9, 1.1))
            clicks   = int(impressions * base_ctr * np.random.uniform(0.85, 1.15))
            conversions = max(0, int(revenue / 2500 * np.random.uniform(0.9, 1.1)))

            records.append({
                "date":        date.strftime("%Y-%m-%d"),
                "channel":     channel,
                "spend_inr":   round(spend, 2),
                "revenue_inr": round(revenue, 2),
                "impressions": impressions,
                "clicks":      clicks,
                "conversions": conversions,
            })

    return pd.DataFrame(records)


# ── KPI Calculations ─────────────────────────────────────────

def calculate_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """Adds ROAS, CPA, CTR, and CPM columns to the dataframe."""
    df = df.copy()
    df["roas"]     = (df["revenue_inr"] / df["spend_inr"]).round(2)
    df["ctr_pct"]  = (df["clicks"] / df["impressions"].replace(0, np.nan) * 100).round(3)
    df["cpa_inr"]  = (df["spend_inr"] / df["conversions"].replace(0, np.nan)).round(2)
    df["cpm_inr"]  = (df["spend_inr"] / df["impressions"].replace(0, np.nan) * 1000).round(2)
    return df


def channel_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregates 90-day performance by channel."""
    summary = (
        df.groupby("channel")
        .agg(
            total_spend    = ("spend_inr",   "sum"),
            total_revenue  = ("revenue_inr", "sum"),
            total_clicks   = ("clicks",      "sum"),
            total_impressions = ("impressions", "sum"),
            total_conversions = ("conversions", "sum"),
        )
        .assign(
            roas  = lambda d: (d["total_revenue"] / d["total_spend"]).round(2),
            ctr   = lambda d: (d["total_clicks"] / d["total_impressions"] * 100).round(3),
            cpa   = lambda d: (d["total_spend"] / d["total_conversions"].replace(0, np.nan)).round(2),
        )
        .reset_index()
        .sort_values("roas", ascending=False)
    )
    return summary


def week_over_week_roas(df: pd.DataFrame) -> pd.DataFrame:
    """Computes weekly ROAS per channel to identify trends."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["week"]  = df["date"].dt.to_period("W").astype(str)

    wow = (
        df.groupby(["week", "channel"])
        .agg(spend=("spend_inr", "sum"), revenue=("revenue_inr", "sum"))
        .assign(roas=lambda d: (d["revenue"] / d["spend"]).round(2))
        .reset_index()
    )
    return wow


# ── Visualizations ────────────────────────────────────────────

def plot_channel_roas(summary: pd.DataFrame) -> None:
    """Bar chart — ROAS by channel with target line at 3.0x."""
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = ["#016fd0" if r >= 3.0 else "#f5a623" for r in summary["roas"]]
    bars = ax.barh(summary["channel"], summary["roas"], color=colors, edgecolor="white")

    for bar, val in zip(bars, summary["roas"]):
        ax.text(val + 0.05, bar.get_y() + bar.get_height() / 2,
                f"{val}x", va="center", fontweight="bold")

    ax.axvline(x=3.0, color="red", linestyle="--", linewidth=1.2, label="Target ROAS (3.0x)")
    ax.set_xlabel("ROAS")
    ax.set_title("90-Day ROAS by Channel", fontsize=14, fontweight="bold")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig("channel_roas.png", dpi=150, bbox_inches="tight")
    plt.show()


def plot_weekly_roas_trend(wow: pd.DataFrame) -> None:
    """Line chart — weekly ROAS trend per channel."""
    fig, ax = plt.subplots(figsize=(13, 5))
    palette = sns.color_palette("tab10", n_colors=wow["channel"].nunique())

    for i, (channel, group) in enumerate(wow.groupby("channel")):
        ax.plot(group["week"], group["roas"], marker="o", label=channel,
                color=palette[i], linewidth=1.8, markersize=4)

    ax.axhline(y=3.0, color="red", linestyle="--", linewidth=1, label="Target (3.0x)")
    ax.set_xlabel("Week")
    ax.set_ylabel("ROAS")
    ax.set_title("Weekly ROAS Trend — All Channels", fontsize=14, fontweight="bold")
    ax.legend(loc="upper left", fontsize=9)
    plt.xticks(rotation=45, ha="right", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig("weekly_roas_trend.png", dpi=150, bbox_inches="tight")
    plt.show()


def plot_spend_vs_revenue(summary: pd.DataFrame) -> None:
    """Scatter plot — spend vs revenue bubble chart sized by conversions."""
    fig, ax = plt.subplots(figsize=(9, 6))
    scatter = ax.scatter(
        summary["total_spend"] / 1000,
        summary["total_revenue"] / 1000,
        s=summary["total_conversions"] * 3,
        c=summary["roas"],
        cmap="RdYlGn",
        alpha=0.85,
        edgecolors="white",
        linewidths=0.8,
    )

    for _, row in summary.iterrows():
        ax.annotate(row["channel"],
                    xy=(row["total_spend"] / 1000, row["total_revenue"] / 1000),
                    xytext=(5, 5), textcoords="offset points", fontsize=9)

    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label("ROAS", fontsize=10)

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:.0f}K"))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda y, _: f"₹{y:.0f}K"))
    ax.set_xlabel("Total Spend (INR)", fontsize=11)
    ax.set_ylabel("Total Revenue (INR)", fontsize=11)
    ax.set_title("Spend vs Revenue — Bubble size = Conversions", fontsize=13, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig("spend_vs_revenue.png", dpi=150, bbox_inches="tight")
    plt.show()


# ── Export ────────────────────────────────────────────────────

def export_looker_ready_csv(df: pd.DataFrame, summary: pd.DataFrame) -> None:
    """Exports cleaned data for direct upload into Looker Studio / Power BI."""
    df.to_csv("daily_campaign_data.csv", index=False)
    summary.to_csv("channel_summary.csv", index=False)
    print("  Exported → daily_campaign_data.csv")
    print("  Exported → channel_summary.csv")


# ── Main ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Loading campaign data...")
    df = generate_campaign_data()
    df = calculate_kpis(df)

    summary = channel_summary(df)
    wow     = week_over_week_roas(df)

    print("\n── 90-Day Channel Summary ─────────────────────")
    print(summary[["channel", "total_spend", "total_revenue", "roas", "ctr", "cpa",
                    "total_conversions"]].to_string(index=False))

    print("\n── Generating charts... ────────────────────────")
    plot_channel_roas(summary)
    plot_weekly_roas_trend(wow)
    plot_spend_vs_revenue(summary)

    print("\n── Exporting CSVs for Looker Studio... ─────────")
    export_looker_ready_csv(df, summary)

    print("\nDone.")
