import json
import pytest
from projects.manipulator import embodiment_radial_cross_task_coverage as study


def inputs():
    return {n:json.loads(study.choice.entry.SOURCE.with_name(f"embodiment-{n}-v1.json").read_bytes()) for n in study.PINS}


def test_roster_preserves_protocol_and_missing_outcomes():
    report = study.audit()
    assert report["training_families"]==["dogleg","terrace"]
    rows = report["rows"]
    assert len({r["task_id"] for r in rows})==5 and len(rows)==7
    assert {r["task"]["family"] for r in rows}=={"arch","shelf_lift","vertical_approach"}
    abstained = [r for r in rows if r["policy"]=="abstained"]
    assert len(abstained)==3 and all(r["sampled_gate_pass"] is None and r["task_success"] is None and
                                    r["signed_support_distance_m"]>0 for r in abstained)
    assert sum(r["task_success"] is True for r in rows)==3
    failed, = [r for r in rows if r["task_success"] is False]
    assert failed["site_status"][-3:]==["blocked"]*3 and failed["failed_gates"]==["stress_pa"]
    assert failed["completion_s"] is None


def test_cross_wall_substitution_or_changed_model_rejected():
    data,route=inputs(),study.choice.audit()
    route["designs"]["3.5"]=route["designs"]["4.0"]
    with pytest.raises(ValueError,match="identity"):
        study.summarize(data,route)
    data["radial-vertical-preflight"]["policy_model_sha256"]="wrong"
    with pytest.raises(ValueError,match="identity"):
        study.summarize(data,study.choice.audit())


def test_rejects_duplicate_placement_leak_and_missing_evidence():
    route=study.choice.audit()
    data=inputs()
    rows=data["radial-vertical-preflight"]["rows"]
    rows[1]=rows[0]
    with pytest.raises(ValueError,match="Duplicate"):
        study.summarize(data,route)
    data=inputs()
    data["radial-two-origin-choice"]["task_groups"][0]["split"]="train"
    with pytest.raises(ValueError,match="split"):
        study.summarize(data,route)
    data=inputs()
    data["radial-vertical-sixth-leg"]["final_waypoint_passed"]=False
    with pytest.raises(ValueError,match="execution"):
        study.summarize(data,route)
