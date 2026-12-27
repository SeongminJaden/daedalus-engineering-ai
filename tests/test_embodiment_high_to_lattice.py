import copy
import math
import pytest
from projects.manipulator import embodiment_high_to_lattice as study


def test_authorized_handoff_and_no_reset_replay(monkeypatch):
    def no_plant(*args):
        raise AssertionError("Withheld action launched a plant")
    monkeypatch.setattr(study.relay.socket,"execute",no_plant)
    report=study.audit()
    assert study.io.digest(report["protocol"])==report["protocol_sha256"]
    src=study.io.pinned(study.choice.STRATA)["cases"]["95"]
    assert report["new_plant_runs"]==0
    for new,old in zip(report["rows"],src["rows"],strict=True):
        assert new["start"]==old["start"] and new["new_witnesses"]=={}
        frozen=new["branches"]["frozen"]
        assert frozen["first"]["status"]=="abstained" and frozen["state"] is None
        assert frozen["second_status"]=="blocked_predecessor" and frozen["action"] is None
        combined=new["branches"]["combined"]
        prior=old["executions"][old["policies"]["combined"]["execution"]]["run"]
        assert combined["first"]["trace"]==prior["trace_sha256"]
        assert combined["state"]=={k:prior["trace"][-1][k] for k in study.FIELDS}
        assert combined["state"]["qd_rad_s"]!=[0.]*6
        assert math.dist(combined["state"]["q_rad"],combined["state"]["reference_q_rad"])>0
        assert combined["second_status"]=="abstained" and combined["second_physical_passed"] is None
        assert combined["action"]["margin_m"]>.005 and combined["training_delta_gap_m"]>=.004
        assert not combined["route_passed"]


def test_tampered_first_leg_refused_before_query():
    src=study.io.pinned(study.choice.STRATA)["cases"]["95"]
    row=copy.deepcopy(src["rows"][0])
    reg=src["registration"]
    first=row["executions"][row["policies"]["combined"]["execution"]]
    initial={k:first["run"]["trace"][0][k] for k in study.FIELDS}
    first["run"]["trace"][-1]["qd_rad_s"][0]=0.
    with pytest.raises(ValueError,match="trace"):
        study.handoff(row,"combined",reg["body"]["combined_model_sha256"],reg,initial)
