import json
import math
import pytest
from projects.manipulator import embodiment_arch_interior_point_ik as model


def test_paired_archived_ik_and_failure_controls():
    data = model.study()
    path = model.route.local.base.fixed.bc.ROOT/"embodiment-arch-interior-point-ik-v1.json"
    assert path.read_bytes() == (json.dumps(data,indent=2,allow_nan=False)+"\n").encode()
    assert len(data["rows"]) == 6
    for row in data["rows"]:
        ik = row["ik"]
        assert ik["retarget_error_m"] == pytest.approx(math.dist(row["achieved_m"],row["target_m"]))
        if row["case"] == "unreachable_control":
            assert ik["position_status"] == "outside_reach_bound" and ik["iterations_used"] == 0
            assert ik["retarget_q_rad"] == data["seed_rad"]
        else:
            assert ik["position_status"] == "reached" and ik["within_joint_limits"]
            assert row["residual_m"] <= .0001


def test_copied_arch_point_rejected(monkeypatch):
    monkeypatch.setattr(model,"TARGET_M",[.455,.186,.029])
    with pytest.raises(ValueError,match="repeats"):
        model.study()
