import numpy as np
import pytest
from pathlib import Path
import json

from projects.manipulator.embodiment_independent_targets import (
    DEFAULT_SEED,
    DEFAULT_TARGETS,
    independent_targets,
)


def test_targets_reset_identical_seed_and_are_deterministic():
    first = independent_targets()
    second = independent_targets()
    assert first == second
    assert first["seed_policy"] == "reset_to_identical_seed_for_each_target"
    assert [r["target_m"] for r in first["rows"]] == [list(p) for p in DEFAULT_TARGETS]
    assert len({r["target_id"] for r in first["rows"]}) == len(DEFAULT_TARGETS)
    for row in first["rows"]:
        assert row["seed_q_rad"] == list(DEFAULT_SEED)
        assert row["result"]["position_status"] == "reached"
        assert row["result"]["retarget_error_m"] <= first["position_tolerance_m"]


def test_unreachable_target_is_retained_without_changing_other_seed():
    result = independent_targets((*DEFAULT_TARGETS, (.85, .18, .02)))
    assert [r["status"] for r in result["rows"]] == ["reached", "reached", "reached", "outside_reach_bound"]
    assert all(r["seed_q_rad"] == list(DEFAULT_SEED) for r in result["rows"])
    assert result["rows"][-1]["result"]["success"] is False


def test_reordering_targets_does_not_change_per_target_solution():
    forward = independent_targets()
    reverse = independent_targets(tuple(reversed(DEFAULT_TARGETS)))
    a = {row["target_id"]: row["result"] for row in forward["rows"]}
    b = {row["target_id"]: row["result"] for row in reverse["rows"]}
    assert a == b


def test_versioned_archive_is_byte_exact():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-independent-cartesian-targets-v1.json"
    expected = json.dumps(independent_targets(), sort_keys=True, indent=2, allow_nan=False) + "\n"
    assert path.read_text(encoding="utf-8") == expected


@pytest.mark.parametrize("kwargs", [
    {"seed_q": (0.,)},
    {"targets": ((float("nan"), 0., 0.),)},
    {"tolerance_m": 0.},
])
def test_invalid_inputs_rejected(kwargs):
    with pytest.raises(ValueError):
        independent_targets(**kwargs)
