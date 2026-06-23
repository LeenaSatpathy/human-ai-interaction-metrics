"""Generate synthetic interaction logs with realistic structure.

Two latent user profiles are modeled so downstream metrics have something to
discriminate:

* **calibrated** users accept good suggestions, edit them moderately, and
  reject when latency is high or the suggestion is poor.
* **over-reliant** users accept almost everything quickly with little editing,
  which the metrics layer is designed to surface as a risk pattern.

This is for prototyping/visualizing the metrics, not a claim about real users.
"""

from __future__ import annotations

import random

import pandas as pd

from .schema import InteractionEvent


def _make_session(
    rng: random.Random,
    session_id: str,
    user_id: str,
    profile: str,
    n_turns: int,
    start_ts: float,
) -> list[InteractionEvent]:
    events: list[InteractionEvent] = []
    ts = start_ts
    task_id = f"{session_id}-task1"
    turns_in_task = 0

    for turn in range(n_turns):
        latency = rng.lognormvariate(6.4, 0.5)  # ~600ms..several seconds
        suggestion_chars = rng.randint(40, 600)
        quality = rng.random()  # latent suggestion quality 0..1

        if profile == "over_reliant":
            accept_p = 0.9
            dwell = rng.lognormvariate(6.0, 0.4)          # short dwell
            edit_frac = rng.uniform(0.0, 0.08)            # barely edits
        else:  # calibrated
            # accept good suggestions, punish slow/poor ones
            accept_p = max(0.05, min(0.95, quality - (latency > 4000) * 0.3))
            dwell = rng.lognormvariate(7.1, 0.5)          # reads before acting
            edit_frac = rng.uniform(0.05, 0.5) * (1 - quality)

        accepted = rng.random() < accept_p
        edited = int(suggestion_chars * edit_frac) if accepted else 0

        turns_in_task += 1
        # Close a task every ~4-7 turns.
        close = turns_in_task >= rng.randint(4, 7)
        if close:
            if profile == "over_reliant":
                outcome = rng.choices(OUTCOMES_W, [0.6, 0.25, 0.15])[0]
            else:
                outcome = rng.choices(OUTCOMES_W, [0.8, 0.12, 0.08])[0]
        else:
            outcome = "success"  # provisional; overwritten at close below

        events.append(
            InteractionEvent(
                session_id=session_id,
                turn_id=turn,
                timestamp=round(ts, 3),
                user_id=user_id,
                task_id=task_id,
                latency_ms=round(latency, 1),
                suggestion_chars=suggestion_chars,
                accepted=accepted,
                dwell_ms=round(dwell, 1),
                edited_chars=edited,
                outcome=outcome,
            )
        )

        ts += dwell / 1000 + rng.uniform(2, 20)
        if close:
            turns_in_task = 0
            task_id = f"{session_id}-task{int(task_id.split('task')[1]) + 1}"

    return events


OUTCOMES_W = ("success", "fail", "abandon")


def generate(
    n_users: int = 12,
    sessions_per_user: int = 2,
    turns_per_session: int = 18,
    over_reliant_fraction: float = 0.35,
    seed: int = 7,
) -> pd.DataFrame:
    """Return a DataFrame of synthetic :class:`InteractionEvent` rows."""
    rng = random.Random(seed)
    rows: list[dict] = []
    ts = 1_700_000_000.0

    for u in range(n_users):
        user_id = f"u{u:03d}"
        profile = "over_reliant" if rng.random() < over_reliant_fraction else "calibrated"
        for s in range(sessions_per_user):
            session_id = f"{user_id}-s{s}"
            session = _make_session(
                rng, session_id, user_id, profile, turns_per_session, ts
            )
            rows.extend(e.to_dict() for e in session)
            ts += 3600

    df = pd.DataFrame(rows)
    return df
