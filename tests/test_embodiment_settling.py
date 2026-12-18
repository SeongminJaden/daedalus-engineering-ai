from pathlib import Path
import pytest

from projects.manipulator.embodiment_rollout import rollout_rows
from projects.manipulator.embodiment_settling import settling_rows


DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
ARGS = (DATA/"embodiment-policy-v1.json",DATA/"embodiment-return-v1.json")


def test_hold_preserves_prefix_and_settling_requires_velocity():
    baseline = list(rollout_rows(*ARGS,speeds=(4.,)*6,accelerations=(8.,)*6))
    extended = list(rollout_rows(*ARGS,speeds=(4.,)*6,accelerations=(8.,)*6,hold_s=2.))
    by_pair = {(r["pair_id"],r["design_sha256"]):r for r in extended}
    for r in baseline:
        assert by_pair[r["pair_id"],r["design_sha256"]]["q_rad"] == r["q_rad"]
        assert by_pair[r["pair_id"],r["design_sha256"]]["qd_rad_s"] == r["qd_rad_s"]
    rows = list(settling_rows(*ARGS))
    assert len({r["pair_id"] for r in rows})==3
    assert [r["settled"] for r in rows]==[True,False,True,True,True,True]
    assert rows[1]["final_error_m"] < .005
    assert all(r["hold_samples"]==20 for r in rows)


def test_insufficient_hold_samples_fail_even_at_relaxed_velocity():
    rows = list(settling_rows(*ARGS,hold_s=.15,speed_tolerance=100,consecutive=3))
    assert all(r["hold_samples"]==2 and not r["settled"] for r in rows)
    with pytest.raises(ValueError):
        next(settling_rows(*ARGS,consecutive=0))
