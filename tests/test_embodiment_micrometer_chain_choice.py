import copy
import pytest
from projects.manipulator import embodiment_micrometer_chain_choice as study


def test_horizons_and_nontransferable_baseline():
    d = study.audit()
    decisions = d["scenarios"]
    for name,expected in (("registered",("3.59","3.59")),("stress_90k",("3.61",None)),
                          ("stress_91_5k",("3.59","3.61")),("joint_reserve",("3.59",None))):
        ctx = decisions[name]
        assert ctx["from_achieved_high"]["isotropic"]["selected"] == expected[0]
        assert ctx["from_achieved_high"]["combined"]["selected"] == expected[0]
        assert ctx["full_chain"]["isotropic"]["selected"] == expected[1]
        assert ctx["full_chain"]["combined"]["selected"] is None
    for row in decisions["registered"]["full_chain"]["combined"]["designs"].values():
        assert row["tasks"]["high"]["source_status"] == "abstained"
        assert row["tasks"]["strip"]["trace"] is None


def test_missing_physical_record_disqualifies_design():
    data = study.inventory()
    model = data["models"]["isotropic"]
    del data["designs"]["3.59"]["policies"][model]["high"]
    r = study.prior.choose(data,model,study.prior.CAPS,study.CHAIN)
    assert r["selected"] == "3.61" and r["designs"]["3.59"]["status"] == "unassessed"


def test_rejects_rehashed_trace_with_reset_velocity():
    doc = study.io.read(study.io.choice.ROOT,study.ADAPTED)
    row = doc["route"][0]
    w = copy.deepcopy(row["adapted"])
    tr = w["run"]["trace"]
    tr[0]["qd_rad_s"] = [0.]*6
    w["run"]["trace_sha256"] = w["assessment"]["trace_sha256"] = study.digest(tr)
    with pytest.raises(ValueError,match="handoff"):
        study.inspect_motion(w,row["start"],w["assessment"]["goal_m"])
