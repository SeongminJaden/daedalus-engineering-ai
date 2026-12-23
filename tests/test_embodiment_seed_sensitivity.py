import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from core.assembly import forward_kinematics
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_pilot import _digest
from projects.manipulator.embodiment_seed_sensitivity import (
    OUTSIDE_TARGET,
    SOURCE,
    SOURCE_SHA256,
    STEP_RAD,
    DATA,
    study,
)


def test_archive_is_deterministic_complete_and_byte_exact():
    first = study()
    assert first == study()
    assert hashlib.sha256((DATA / SOURCE).read_bytes()).hexdigest() == SOURCE_SHA256
    assert len(first["seeds"]) == 13
    assert len(first["rows"]) == 52
    assert Counter(row["status"] for row in first["baseline_rows"]) == {
        "reached": 3, "outside_reach_bound": 1,
    }
    assert Counter(row["status"] for row in first["rows"]) == {
        "reached": 39, "outside_reach_bound": 13,
    }
    path = DATA / "embodiment-seed-sensitivity-v1.json"
    expected = json.dumps(first, sort_keys=True, indent=2, allow_nan=False) + "\n"
    assert path.read_text(encoding="utf-8") == expected


def test_seed_roster_is_baseline_and_single_joint_basis_pairs():
    data = study()
    seeds = data["seeds"]
    assert seeds[0]["delta_rad"] == [0.] * 6
    assert len({seed["seed_id"] for seed in seeds}) == 13
    for index, seed in enumerate(seeds[1:]):
        changed = [i for i, delta in enumerate(seed["delta_rad"]) if delta]
        assert len(changed) == 1
        assert abs(seed["delta_rad"][changed[0]]) == pytest.approx(STEP_RAD)
        assert seed["sign"] in (-1, 1)
        paired = seeds[1 + (index // 2) * 2: 3 + (index // 2) * 2]
        assert paired[0]["changed_joint"] == paired[1]["changed_joint"]
        assert paired[0]["sign"] == -paired[1]["sign"]
    assert data["baseline_rows"][-1]["target_m"] == list(OUTSIDE_TARGET)


def test_fk_residual_witness_and_outside_reach_status_are_independent():
    data = study()
    arm = build_arm()
    for row in data["rows"]:
        result = row["result"]
        q = result["retarget_q_rad"]
        fk = forward_kinematics(arm, q).tool_position()
        measured = sum((a-b)**2 for a, b in zip(fk, row["target_m"], strict=True))**.5
        assert measured == pytest.approx(result["retarget_error_m"], abs=1e-10)
        assert result["position_status"] == row["status"]
        if row["target_m"] == list(OUTSIDE_TARGET):
            assert row["status"] == "outside_reach_bound"
            assert result["success"] is False
        else:
            assert row["status"] == "reached"
