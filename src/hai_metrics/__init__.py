"""Measure human-AI interaction behaviors from event logs."""

from .generate import generate
from .io_utils import load_events, validate
from .metrics import MetricsResult, compute, over_reliance_flags
from .report import save_dashboard, text_report
from .schema import InteractionEvent

__all__ = [
    "generate",
    "load_events",
    "validate",
    "compute",
    "over_reliance_flags",
    "MetricsResult",
    "text_report",
    "save_dashboard",
    "InteractionEvent",
]

__version__ = "0.1.0"
