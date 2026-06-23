"""Render metrics as text and an optional PNG dashboard."""

from __future__ import annotations

from pathlib import Path

from .metrics import MetricsResult


def text_report(result: MetricsResult, top_n: int = 5) -> str:
    lines = ["Human-AI Interaction Metrics", "=" * 30]
    lines += result.summary_lines()
    pu = result.per_user
    if pu is not None and not pu.empty:
        worst = pu.sort_values("over_reliance_rate", ascending=False).head(top_n)
        lines += ["", f"Top {top_n} users by over-reliance rate:"]
        for _, row in worst.iterrows():
            lines.append(
                f"  {row['user_id']}: over-reliance {row['over_reliance_rate']:.0%}, "
                f"accept {row['acceptance_rate']:.0%}, "
                f"edit {row['mean_edit_ratio']:.0%}"
            )
    return "\n".join(lines)


def save_dashboard(result: MetricsResult, path: str | Path) -> Path:
    """Write a 4-panel PNG dashboard. Returns the output path."""
    import matplotlib

    matplotlib.use("Agg")  # headless
    import matplotlib.pyplot as plt

    pu = result.per_user
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    fig.suptitle("Human-AI Interaction Metrics", fontsize=14, fontweight="bold")

    ax = axes[0, 0]
    ax.hist(pu["acceptance_rate"], bins=10, color="#3b82f6", edgecolor="white")
    ax.set_title("Acceptance rate per user")
    ax.set_xlabel("acceptance rate")
    ax.set_ylabel("users")

    ax = axes[0, 1]
    ax.scatter(
        pu["acceptance_rate"], pu["over_reliance_rate"],
        c="#ef4444", alpha=0.7, edgecolor="white",
    )
    ax.set_title("Acceptance vs over-reliance")
    ax.set_xlabel("acceptance rate")
    ax.set_ylabel("over-reliance rate")

    ax = axes[1, 0]
    ax.hist(pu["mean_edit_ratio"].dropna(), bins=10, color="#10b981", edgecolor="white")
    ax.set_title("Mean edit ratio per user")
    ax.set_xlabel("edit ratio")
    ax.set_ylabel("users")

    ax = axes[1, 1]
    o = result.overall
    bars = ["accept", "over-rel.", "task succ."]
    vals = [o["acceptance_rate"], o["over_reliance_rate"], o["task_success_rate"]]
    ax.bar(bars, vals, color=["#3b82f6", "#ef4444", "#10b981"])
    ax.set_ylim(0, 1)
    ax.set_title("Overall rates")

    fig.tight_layout(rect=(0, 0, 1, 0.96))
    out = Path(path)
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return out
