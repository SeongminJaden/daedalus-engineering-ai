import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_heldout_holding_torque as study


def test_archive_holding_screen_preserves_unreachable_rows_and_controlling_joint():
    doc = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-heldout-holding-torque-v1.json"
    assert doc == json.loads(path.read_bytes())
    rows = [r for c in doc["cases"] for r in c["rows"]]
    assessed = [r["holding"] for r in rows if r["holding"]]
    assert len(assessed) == 42 and len(rows) == 72
    assert all(r["ik_status"] == "outside_reach_bound" for r in rows if r["holding"] is None)
    assert all(h["passes"] for h in assessed)
    for h in assessed:
        np.testing.assert_allclose(np.add(h["unloaded_nm"],h["payload_increment_nm"]), h["loaded_nm"])
        np.testing.assert_allclose(10 - np.abs(h["loaded_nm"]), h["margins_nm"])
    critical = min(assessed,key=lambda h:h["minimum_margin_nm"])
    assert critical["limiting_joint"] == "j2_shoulder"
    assert critical["minimum_margin_nm"] == pytest.approx(4.83956723)


def test_payload_contribution_is_wall_independent_at_identical_poses():
    groups = {}
    for c in study.study()["cases"]:
        for r in c["rows"]:
            if r["holding"]:
                groups.setdefault((c["length_m"],r["pose_sha256"]), []).append(r["holding"]["payload_increment_nm"])
    assert all(len(v) == 3 and v[0] == v[1] == v[2] for v in groups.values())
