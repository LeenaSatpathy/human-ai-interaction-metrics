# human-ai-interaction-metrics

A toolkit for **measuring how people actually use AI suggestions** from
interaction logs — acceptance, trust calibration (do users review and edit, or
rubber-stamp?), and adoption barriers (what correlates with rejection or
abandonment?).

It works on tool-agnostic event logs, so the same analysis applies to a coding
copilot, a writing assistant, or an analytics chatbot.

> Built as an applied-R&D prototype for studying human-AI teaming and AI
> adoption in knowledge work.

## What it measures

| Metric | Question it answers |
| --- | --- |
| Acceptance rate | Are people using AI output at all? |
| Mean edit ratio | When they accept, how much do they rewrite? |
| **Over-reliance rate** | How often is output accepted fast with ~no edits? |
| Task success rate | Do AI-assisted tasks resolve successfully? |
| Latency→reject correlation | Does slowness drive rejection (an adoption barrier)? |

Over-reliance is a behavioral proxy: a suggestion **accepted below a dwell-time
floor with negligible editing**. It's meant to be prototyped then validated, not
treated as ground truth.

## Install

```bash
pip install -e .
```

## Use

```bash
# 1. Generate a synthetic log (two latent user profiles: calibrated / over-reliant)
python -m hai_metrics generate --out events.csv --users 12

# 2. Analyze it, with an optional PNG dashboard
python -m hai_metrics analyze events.csv --dashboard dashboard.png
```

Sample output:

```
acceptance rate         : 70.6%
mean edit ratio (acc.)  : 5.6%
over-reliance rate      : 13.9%
task success rate       : 77.7%
latency→reject corr     : +0.03

Top 5 users by over-reliance rate:
  u000: over-reliance 36%, accept 100%, edit 3%
  ...
```

## Event schema

Each row is one suggestion shown to a user and what they did with it:

`session_id, turn_id, timestamp, user_id, task_id, latency_ms,
suggestion_chars, accepted, dwell_ms, edited_chars, outcome`

Bring your own logs as CSV or JSON — `load_events()` validates the schema and
coerces dtypes.

## Library use

```python
from hai_metrics import load_events, compute, text_report

result = compute(load_events("events.csv"))
print(result.overall["over_reliance_rate"])
print(text_report(result))
result.per_user.to_csv("per_user.csv", index=False)
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
