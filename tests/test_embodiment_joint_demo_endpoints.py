from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from core.assembly import forward_kinematics
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_joint_demo import evaluate
from projects.manipulator.embodiment_joint_demo_endpoints import audit

FIXTURE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-joint-demo-fixture-v1.json"
PIN = "79e1d17ef4cffde70a1f104652c4d5b13fc1166a4487d7e53b72f36fd7ccf1ac"


def test_signed_endpoint_shifts_follow_forearm_axis():
    receipt = evaluate(FIXTURE, PIN, "development")
    report = audit(receipt)
    assert len(report["samples"]) == 4
    for sample in report["samples"][:3]:
        rows = sample["design_rows"]
        axis = forward_kinematics(build_arm(), rows["nominal"]["q_rad"]).link_transforms["forearm"][:3, 0]
        for comparison, distance in zip(sample["comparisons"], [-.02, .02, .04], strict=True):
            np.testing.assert_allclose(comparison["delta_xyz_m"], distance * axis, atol=2e-16, rtol=0.)
            assert comparison["distance_m"] == pytest.approx(abs(distance))
    failed = report["samples"][-1]
    assert all(row in receipt["rows"] and row["rejected_joints"] == ["j3_elbow"]
               for row in failed["design_rows"].values())
    assert all(c["distance_m"] is None and c["delta_xyz_m"] is None for c in failed["comparisons"])
    receipt["rows"].reverse()
    assert audit(receipt)["samples"] == report["samples"]


@pytest.mark.parametrize("change", ["duplicate", "missing", "truncated", "time", "pair", "status"])
def test_unpairable_receipts_fail_closed(change):
    receipt = evaluate(FIXTURE, PIN, "development")
    rows = receipt["rows"]
    if change == "duplicate":
        rows.append(deepcopy(rows[0]))
    elif change == "missing":
        rows.pop()
    elif change == "truncated":
        receipt["rows"] = [r for r in rows if r["sample"] < 3]
    elif change == "time":
        rows[0]["time_s"] += .01
    elif change == "pair":
        rows[0]["pair_id"] = rows[1]["pair_id"]
    else:
        rows[-1]["status"] = "projected"
    with pytest.raises(ValueError):
        audit(receipt)


def test_rejected_source_preserved():
    report = audit(evaluate(FIXTURE, PIN, "held_out"))
    assert report["lineage"]["status"] == "rejected_source"
    assert "split" in report["lineage"]["reason"]
    assert report["samples"] == []
