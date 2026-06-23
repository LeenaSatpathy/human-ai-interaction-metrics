"""Compute human-AI collaboration metrics from an event log.

The metrics fall into three groups that map to common applied-research
questions:

1. **Engagement / acceptance** — are people using the AI's output at all?
2. **Trust calibration** — when they accept, do they review and edit, or rubber-stamp?
3. **Adoption barriers** — what correlates with rejection or abandonment?

Over-reliance is approximated as: accepting a suggestion with very low dwell
time *and* almost no editing. That is a behavioral proxy, not ground truth, but
it is exactly the kind of signal a lab would prototype and then validate.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# A suggestion accepted faster than this (ms) with near-zero edits looks
# like unreflective acceptance.
DEFAULT_DWELL_FLOOR_MS = 800.0
DEFAULT_EDIT_FLOOR = 0.02


@dataclass
class MetricsResult:
    overall: dict = field(default_factory=dict)
    per_user: pd.DataFrame | None = None
    per_session: pd.DataFrame | None = None

    def summary_lines(self) -> list[str]:
        o = self.overall
        return [
            f"events analyzed         : {o['n_events']}",
            f"unique users            : {o['n_users']}",
            f"acceptance rate         : {o['acceptance_rate']:.1%}",
            f"mean edit ratio (acc.)  : {o['mean_edit_ratio']:.1%}",
            f"median latency (ms)     : {o['median_latency_ms']:.0f}",
            f"over-reliance rate      : {o['over_reliance_rate']:.1%}",
            f"task success rate       : {o['task_success_rate']:.1%}",
            f"latency→reject corr     : {o['latency_reject_corr']:+.2f}",
        ]


def _edit_ratio_series(df: pd.DataFrame) -> pd.Series:
    ratio = df["edited_chars"] / df["suggestion_chars"].replace(0, np.nan)
    return ratio.where(df["accepted"], other=np.nan)


def over_reliance_flags(
    df: pd.DataFrame,
    dwell_floor_ms: float = DEFAULT_DWELL_FLOOR_MS,
    edit_floor: float = DEFAULT_EDIT_FLOOR,
) -> pd.Series:
    """Boolean Series: accepted quickly with negligible editing."""
    ratio = _edit_ratio_series(df).fillna(1.0)
    return (
        df["accepted"]
        & (df["dwell_ms"] < dwell_floor_ms)
        & (ratio < edit_floor)
    )


def _task_success_rate(df: pd.DataFrame) -> float:
    # Use the last recorded outcome per task as its resolution.
    last = df.sort_values("turn_id").groupby("task_id")["outcome"].last()
    if last.empty:
        return float("nan")
    return float((last == "success").mean())


def _latency_reject_corr(df: pd.DataFrame) -> float:
    rejected = (~df["accepted"]).astype(float)
    if df["latency_ms"].std(ddof=0) == 0:
        return 0.0
    return float(np.corrcoef(df["latency_ms"], rejected)[0, 1])


def compute(
    df: pd.DataFrame,
    dwell_floor_ms: float = DEFAULT_DWELL_FLOOR_MS,
    edit_floor: float = DEFAULT_EDIT_FLOOR,
) -> MetricsResult:
    """Compute overall, per-user, and per-session metrics."""
    df = df.copy()
    df["edit_ratio"] = _edit_ratio_series(df)
    df["over_reliant"] = over_reliance_flags(df, dwell_floor_ms, edit_floor)

    overall = {
        "n_events": int(len(df)),
        "n_users": int(df["user_id"].nunique()),
        "acceptance_rate": float(df["accepted"].mean()),
        "mean_edit_ratio": float(df["edit_ratio"].mean(skipna=True)),
        "median_latency_ms": float(df["latency_ms"].median()),
        "over_reliance_rate": float(df["over_reliant"].mean()),
        "task_success_rate": _task_success_rate(df),
        "latency_reject_corr": _latency_reject_corr(df),
    }

    per_user = (
        df.groupby("user_id")
        .agg(
            events=("turn_id", "size"),
            acceptance_rate=("accepted", "mean"),
            mean_edit_ratio=("edit_ratio", "mean"),
            over_reliance_rate=("over_reliant", "mean"),
            median_latency_ms=("latency_ms", "median"),
        )
        .reset_index()
    )

    per_session = (
        df.groupby("session_id")
        .agg(
            events=("turn_id", "size"),
            acceptance_rate=("accepted", "mean"),
            over_reliance_rate=("over_reliant", "mean"),
        )
        .reset_index()
    )

    return MetricsResult(overall=overall, per_user=per_user, per_session=per_session)
