import json
import pytest
from projects.manipulator import embodiment_tcp_contact_choice as study


def test_byte_parity_and_pinned_masses():
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    passive=study.duration.motion.holding.passive
    p=json.loads(passive.ARCHIVE.read_text())
    for c in d["candidates"]:
        part=p["cases"][c["wall_mm"]]
        assert (c["forearm_mass_kg"],c["design_sha256"])==(part["forearm_mass_kg"],part["design_sha256"])
    assert d["other_joint_ratings"] is None


def test_pareto_and_failures():
    d=json.loads(study.ARCHIVE.read_text())
    tight,lower=d["budgets"]["mass_limited"],d["budgets"]["shoulder_limited"]
    assert tight["frontier"]==["3.5mm-25ms","3.5mm-50ms"]
    assert lower["frontier"]==["3.5mm-50ms"]
    assert tight["statuses"]["4.0mm-25ms"]["failed_limits"]==["forearm_mass_kg"]
    assert lower["statuses"]["3.5mm-25ms"]["failed_limits"]==["peak_shoulder_nm"]
    assert lower["statuses"]["4.0mm-50ms"]["status"]=="passed"


def test_thresholds_ties_missing_evidence_and_no_feasible():
    r=dict(id="b",forearm_mass_kg=.35,peak_shoulder_nm=18.,peak_force_n=1.5,duration_ms=25,travel_pass=True)
    limits=study.BUDGETS["mass_limited"]
    result=study.decision([r,dict(r,id="a")],limits)
    assert result["frontier"]==["a","b"] and result["selected"]=="a"
    result=study.decision([dict(r,peak_force_n=None),dict(r,id="c",travel_pass=False)],limits)
    assert result["statuses"]["b"]["status"]=="unassessed" and result["selected"] is None
    with pytest.raises(ValueError,match="Duplicate"):
        study.decision([r,r],limits)


def test_missing_or_invalid_duration_cannot_enter_frontier():
    from projects.manipulator.embodiment_tcp_contact_choice import decision, BUDGETS
    base = dict(forearm_mass_kg=.3,peak_shoulder_nm=3.,peak_force_n=1.,travel_pass=True)
    rows = [dict(base,id="missing"),dict(base,id="nan",duration_ms=float("nan")),
            dict(base,id="valid",duration_ms=50)]
    result = decision(rows,BUDGETS["shoulder_limited"])
    assert result["selected"] == "valid"
    assert result["statuses"]["missing"]["status"] == "unassessed"
    assert result["statuses"]["nan"]["status"] == "unassessed"
