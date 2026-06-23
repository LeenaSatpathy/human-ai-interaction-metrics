"""CLI: generate synthetic logs or analyze a log file.

    python -m hai_metrics generate --out events.csv
    python -m hai_metrics analyze events.csv --dashboard dash.png
"""

from __future__ import annotations

from pathlib import Path

import click

from .generate import generate as gen
from .io_utils import load_events
from .metrics import compute
from .report import save_dashboard, text_report


@click.group()
@click.version_option(version="0.1.0", prog_name="hai-metrics")
def cli() -> None:
    """Human-AI interaction metrics toolkit."""


@cli.command()
@click.option("--out", type=click.Path(path_type=Path), default="events.csv", show_default=True)
@click.option("--users", default=12, show_default=True)
@click.option("--seed", default=7, show_default=True)
def generate(out: Path, users: int, seed: int) -> None:
    """Write a synthetic interaction log to CSV (or JSON by extension)."""
    df = gen(n_users=users, seed=seed)
    if out.suffix.lower() == ".json":
        df.to_json(out, orient="records", indent=2)
    else:
        df.to_csv(out, index=False)
    click.echo(f"Wrote {len(df)} events for {df['user_id'].nunique()} users to {out}")


@cli.command()
@click.argument("path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--dashboard", type=click.Path(path_type=Path), default=None,
              help="Also write a PNG dashboard to this path.")
@click.option("--dwell-floor-ms", default=800.0, show_default=True)
@click.option("--edit-floor", default=0.02, show_default=True)
def analyze(path: Path, dashboard: Path | None, dwell_floor_ms: float, edit_floor: float) -> None:
    """Compute and print metrics for an interaction log."""
    df = load_events(path)
    result = compute(df, dwell_floor_ms=dwell_floor_ms, edit_floor=edit_floor)
    click.echo(text_report(result))
    if dashboard:
        out = save_dashboard(result, dashboard)
        click.echo(f"\nDashboard written to {out}")


if __name__ == "__main__":
    cli()
