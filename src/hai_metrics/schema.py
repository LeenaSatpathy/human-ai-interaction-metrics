"""Event schema for human-AI interaction logs.

An *event* is one AI suggestion shown to a user and what the user did with it.
The fields are deliberately tool-agnostic so logs from a coding assistant, a
writing copilot, or an analytics chatbot can all be analyzed the same way.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

# Outcome of the task the suggestion belonged to.
OUTCOMES = ("success", "fail", "abandon")


@dataclass
class InteractionEvent:
    session_id: str
    turn_id: int
    timestamp: float          # unix seconds
    user_id: str
    task_id: str
    latency_ms: float         # time the AI took to respond
    suggestion_chars: int     # size of the AI suggestion
    accepted: bool            # did the user accept it?
    dwell_ms: float           # time user spent before accepting/rejecting
    edited_chars: int         # chars changed after acceptance (0 if rejected)
    outcome: str              # one of OUTCOMES, set at task close

    def edit_ratio(self) -> float:
        """Fraction of the accepted suggestion the user rewrote (0..1+)."""
        if not self.accepted or self.suggestion_chars == 0:
            return 0.0
        return self.edited_chars / self.suggestion_chars

    def to_dict(self) -> dict:
        return asdict(self)


REQUIRED_COLUMNS = list(InteractionEvent.__annotations__.keys())
