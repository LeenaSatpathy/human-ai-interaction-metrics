"""Load and validate interaction logs from CSV or JSON."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import REQUIRED_COLUMNS


def load_events(path: str | Path) -> pd.DataFrame:
    """Load a CSV or JSON log into a validated DataFrame."""
    path = Path(path)
    if path.suffix.lower() == ".json":
        df = pd.read_json(path)
    else:
        df = pd.read_csv(path)
    return validate(df)


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Check required columns exist and coerce dtypes; raise on missing fields."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"log is missing required columns: {missing}")

    df = df.copy()
    df["accepted"] = df["accepted"].astype(bool)
    numeric = [
        "turn_id", "timestamp", "latency_ms", "suggestion_chars",
        "dwell_ms", "edited_chars",
    ]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if df[numeric].isna().any().any():
        raise ValueError("non-numeric values found in numeric columns")
    return df
