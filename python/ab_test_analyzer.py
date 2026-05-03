"""
A/B Test Statistical Significance Analyzer
Author  : Unnati Prakash
Context : Used to validate email subject line and CTA button A/B tests
          before rolling out winning variant to full list.

Libraries: pandas, scipy, matplotlib, seaborn
"""

import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
from dataclasses import dataclass


# ── Data Classes ──────────────────────────────────────────────

@dataclass
class ABTestResult:
    variant_a_rate: float
    variant_b_rate: float
    relative_uplift_pct: float
    p_value: float
    confidence_level: float
    is_significant: bool
    winner: str
    sample_size_a: int
    sample_size_b: int


# ── Core Functions ────────────────────────────────────────────

def load_sample_data() -> pd.DataFrame:
    """
    Simulates an email A/B test export from HubSpot.
    Replace this with: pd.read_csv('hubspot_ab_export.csv')
    """
    np.random.seed(42)
    n = 2000

    df = pd.DataFrame({
        "user_id":  range(1, n + 1),
        "variant":  np.random.choice(["A", "B"], size=n),
        "sent":     1,
        "opened":   np.random.binomial(1, p=0.38, size=n),  # baseline ~38% open rate
        "clicked":  np.random.binomial(1, p=0.12, size=n),
        "converted": np.random.binomial(1, p=0.04, size=n),
        "segment":  np.random.choice(["High Engagement", "Medium Engagement", "Low Engagement"], size=n),
    })

    # Variant B gets a 15% lift on opens (simulates better subject line)
    mask_b = df["variant"] == "B"
    extra_opens = np.random.binomial(1, p=0.15, size=mask_b.sum())
    df.loc[mask_b, "opened"] = np.clip(df.loc[mask_b, "opened"] + extra_opens, 0, 1)

    return df


def run_ab_test(df: pd.DataFrame, metric: str = "opened", alpha: float = 0.05) -> ABTestResult:
    """
    Runs a two-proportion z-test to determine if variant B beats variant A.

    Args:
        df     : DataFrame with columns [variant, <metric>]
        metric : Column to test (opened | clicked | converted)
        alpha  : Significance level (default 0.05 → 95% confidence)
    """
    group_a = df[df["variant"] == "A"][metric]
    group_b = df[df["variant"] == "B"][metric]

    n_a, n_b   = len(group_a), len(group_b)
    conv_a     = group_a.sum()
    conv_b     = group_b.sum()
    rate_a     = conv_a / n_a
    rate_b     = conv_b / n_b

    # Two-proportion z-test
    count  = np.array([conv_a, conv_b])
    nobs   = np.array([n_a, n_b])
    z_stat, p_value = stats.proportions_ztest(count, nobs)

    relative_uplift = ((rate_b - rate_a) / rate_a) * 100
    is_significant  = p_value < alpha
    winner = "B" if (is_significant and rate_b > rate_a) else ("A" if (is_significant and rate_a > rate_b) else "No winner yet")

    return ABTestResult(
        variant_a_rate      = round(rate_a * 100, 2),
        variant_b_rate      = round(rate_b * 100, 2),
        relative_uplift_pct = round(relative_uplift, 2),
        p_value             = round(p_value, 4),
        confidence_level    = round((1 - p_value) * 100, 2),
        is_significant      = is_significant,
        winner              = winner,
        sample_size_a       = n_a,
        sample_size_b       = n_b,
    )


def print_report(result: ABTestResult, metric: str) -> None:
    """Prints a clean summary report of the A/B test."""
    print("\n" + "=" * 52)
    print(f"  A/B TEST RESULTS  —  Metric: {metric.upper()}")
    print("=" * 52)
    print(f"  Variant A  :  {result.variant_a_rate}%   (n={result.sample_size_a})")
    print(f"  Variant B  :  {result.variant_b_rate}%   (n={result.sample_size_b})")
    print(f"  Uplift     :  {result.relative_uplift_pct:+.2f}%")
    print(f"  P-value    :  {result.p_value}")
    print(f"  Confidence :  {result.confidence_level}%")
    print(f"  Significant:  {'YES ✓' if result.is_significant else 'NO — collect more data'}")
    print(f"  Winner     :  Variant {result.winner}")
    print("=" * 52)


def plot_results(df: pd.DataFrame, metrics: list[str]) -> None:
    """Plots open, click, and conversion rates side by side for A vs B."""
    fig, axes = plt.subplots(1, len(metrics), figsize=(14, 5))
    fig.suptitle("A/B Test — Variant Performance Comparison", fontsize=15, fontweight="bold")

    colors = {"A": "#016fd0", "B": "#f5a623"}

    for ax, metric in zip(axes, metrics):
        summary = (
            df.groupby("variant")[metric]
            .agg(["sum", "count"])
            .assign(rate=lambda d: d["sum"] / d["count"] * 100)
            .reset_index()
        )
        bars = ax.bar(summary["variant"], summary["rate"],
                      color=[colors[v] for v in summary["variant"]],
                      width=0.5, edgecolor="white")
        for bar, rate in zip(bars, summary["rate"]):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.3,
                    f"{rate:.1f}%", ha="center", va="bottom", fontweight="bold")

        ax.set_title(metric.capitalize() + " Rate", fontsize=12)
        ax.set_ylabel("Rate (%)")
        ax.set_ylim(0, summary["rate"].max() * 1.25)
        ax.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    plt.savefig("ab_test_results.png", dpi=150, bbox_inches="tight")
    plt.show()
    print("\n  Chart saved → ab_test_results.png")


def segment_breakdown(df: pd.DataFrame, metric: str = "opened") -> pd.DataFrame:
    """
    Shows which user segment responds best to each variant.
    Helps decide whether to roll out variant B universally or only to certain segments.
    """
    breakdown = (
        df.groupby(["segment", "variant"])[metric]
        .agg(["sum", "count"])
        .assign(rate=lambda d: round(d["sum"] / d["count"] * 100, 2))
        .reset_index()
        .rename(columns={"sum": "conversions", "count": "users", "rate": f"{metric}_rate_%"})
    )
    return breakdown


# ── Main ──────────────────────────────────────────────────────

if __name__ == "__main__":
    df = load_sample_data()

    metrics_to_test = ["opened", "clicked", "converted"]

    for metric in metrics_to_test:
        result = run_ab_test(df, metric=metric)
        print_report(result, metric)

    print("\n── Segment Breakdown (Open Rate) ──────────────")
    print(segment_breakdown(df, metric="opened").to_string(index=False))

    plot_results(df, metrics=metrics_to_test)
