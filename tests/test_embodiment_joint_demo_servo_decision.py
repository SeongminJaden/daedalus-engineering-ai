from copy import deepcopy
import hashlib
import json
import pytest

from projects.manipulator import embodiment_joint_demo_servo_decision as audit


def test_frontiers_and_rejections():
    result = audit.screen(audit.SAVED, 0, 4., 100000., .5e-6, 1.)
    assert result["strict_all_stock_frontier"] == []
    assert result["nonadjacent_only_frontier"] == ["short", "nominal"]
    assert result["hardware_eligible_designs"] == []
    assert [c["goal_passes"] for c in result["cases"]] == [0, 2, 0]
    for c in result["cases"]:
        assert c["nonadjacent_only"] and not c["strict_all_stock"]
        assert c["counts"]["achieved"]["adjacent"]["positive_material_overlap"] == 4
        assert c["counts"]["interpolated"]["adjacent"]["positive_material_overlap"] == 30
        assert c["rejected"][0]["rejected_joints"] == ["j3_elbow"]
    raw = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    assert hashlib.sha256(raw).hexdigest() == "297818b3c8d402dc48ac9222d7060bbe9501d1578acfd431a53713ba635e791c"


def test_inclusive_limits_and_minimum_success():
    n = audit.SAVED["cases"][1]
    args = [2, n["peak_applied_nm"], n["peak_root_stress_pa"], n["peak_tip_displacement_m"],
            n["minimum_nonadjacent_gap_mm"]]
    assert audit.screen(audit.SAVED, *args)["nonadjacent_only_frontier"] == ["nominal"]
    args[2] -= 1.
    result = audit.screen(audit.SAVED, *args)
    assert result["nonadjacent_only_frontier"] == []
    assert result["cases"][1]["checks"]["root_stress"] is False
    with pytest.raises(ValueError):
        audit.screen(audit.SAVED, 0, 4., float("nan"), 1., 1.)


def test_missing_or_corrupt_sources(tmp_path):
    fake = tmp_path / "fake.json"
    fake.write_text("{}")
    with pytest.raises(ValueError, match="report hash"):
        audit.verify_sources(fake, fake)
    altered = deepcopy(audit.SAVED)
    altered["cases"][0]["rejected"] = []
    with pytest.raises(ValueError, match="evidence hash"):
        audit.screen(altered, 0, 4., 100000., .5e-6, 1.)
