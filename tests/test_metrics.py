import unittest

import pandas as pd

from hai_metrics import compute, generate, over_reliance_flags
from hai_metrics.io_utils import validate
from hai_metrics.schema import InteractionEvent


def _event(**kw) -> dict:
    base = dict(
        session_id="s", turn_id=0, timestamp=0.0, user_id="u", task_id="t",
        latency_ms=1000.0, suggestion_chars=100, accepted=True,
        dwell_ms=5000.0, edited_chars=20, outcome="success",
    )
    base.update(kw)
    return InteractionEvent(**base).to_dict()


class SchemaTests(unittest.TestCase):
    def test_edit_ratio(self) -> None:
        e = InteractionEvent(**{**_event(edited_chars=25, suggestion_chars=100)})
        self.assertAlmostEqual(e.edit_ratio(), 0.25)

    def test_edit_ratio_rejected_is_zero(self) -> None:
        e = InteractionEvent(**{**_event(accepted=False, edited_chars=0)})
        self.assertEqual(e.edit_ratio(), 0.0)


class OverRelianceTests(unittest.TestCase):
    def test_flags_quick_unedited_acceptance(self) -> None:
        df = pd.DataFrame([
            _event(dwell_ms=300, edited_chars=0, accepted=True),    # over-reliant
            _event(dwell_ms=300, edited_chars=50, accepted=True),   # edited -> not
            _event(dwell_ms=5000, edited_chars=0, accepted=True),   # slow -> not
            _event(dwell_ms=300, edited_chars=0, accepted=False),   # rejected -> not
        ])
        flags = over_reliance_flags(df).tolist()
        self.assertEqual(flags, [True, False, False, False])


class ComputeTests(unittest.TestCase):
    def test_overall_metrics_shape(self) -> None:
        df = generate(n_users=6, seed=1)
        result = compute(df)
        for key in (
            "acceptance_rate", "over_reliance_rate", "task_success_rate",
            "mean_edit_ratio", "latency_reject_corr",
        ):
            self.assertIn(key, result.overall)
        self.assertEqual(result.overall["n_users"], 6)
        self.assertTrue(0.0 <= result.overall["acceptance_rate"] <= 1.0)
        self.assertEqual(len(result.per_user), 6)

    def test_validate_missing_column_raises(self) -> None:
        df = generate(n_users=2, seed=1).drop(columns=["accepted"])
        with self.assertRaises(ValueError):
            validate(df)


class DeterminismTests(unittest.TestCase):
    def test_same_seed_same_data(self) -> None:
        a = generate(n_users=4, seed=42)
        b = generate(n_users=4, seed=42)
        pd.testing.assert_frame_equal(a, b)


if __name__ == "__main__":
    unittest.main()
