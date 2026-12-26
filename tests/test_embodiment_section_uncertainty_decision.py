from copy import deepcopy
import pytest
from projects.manipulator import embodiment_section_uncertainty_decision as study


def test_regeneration_and_transfer():
    d=study.audit()
    assert study.prior.encoded(d).encode()==study.ARCHIVE.read_bytes()
    assert {k:v["body"]["chosen_wall"] for k,v in d["development"].items()}=={
        "point_control":"4.1","moderate":"4.1","torque_sensitive":"4.0","wide":None}
    m,s=(d["transfer"][k] for k in ("manifold","shim_carrier"))
    assert m["moderate"]["selected_status"]=="uncertain"
    bounds=m["moderate"]["scores"]["4.1"]["intervals"]
    assert bounds["stress_pa"]["upper_margin"]==pytest.approx(-240.8050807)
    assert bounds["requested_nm"]["upper_margin"]==pytest.approx(-.011643134)
    assert s["moderate"]["selected_status"]=="robust_feasible"
    assert m["torque_sensitive"]["selected_status"]=="observed_failure"
    assert s["torque_sensitive"]["selected_status"]=="missing_evidence"
    assert s["wide"]["selected_status"]=="abstained"


def test_inclusive_edges_and_absence():
    assert study.interval(9.,1.,10.)["condition"]=="within"
    assert study.interval(9.,1.0001,10.)["condition"]=="straddles"
    assert study.interval(11.,1.,10.)["condition"]=="straddles"
    assert study.interval(12.,1.,10.)["condition"]=="above"
    assert study.interval(.2,.5,10.)["lower"]==0.
    assert study.interval(None,.05,4.)["upper_margin"] is None
    for r in (-1.,float("nan"),float("inf")):
        with pytest.raises(ValueError):
            study.interval(None,r,10.)


def test_development_isolation_and_sealed_receipt():
    data=study.prior.inputs(study.prior.DATA_PATH)
    dev=[r for r in data["episodes"] if r["fixture"]=="spacer"]
    tgt=[r for r in data["episodes"] if r["fixture"]=="manifold"]
    receipt=study.freeze(dev,data["designs"],study.SCENARIOS["moderate"])
    with pytest.raises(ValueError,match="mixed"):
        study.freeze(tgt,data["designs"],study.SCENARIOS["moderate"])
    corrupted=deepcopy(receipt)
    corrupted["body"]["radii"]["requested_nm"]=0.
    with pytest.raises(ValueError,match="receipt"):
        study.evaluate(corrupted,tgt,data["designs"],"manifold")
    changed=deepcopy(tgt)
    for r in changed:
        r["outcome"]["observed_peaks"]["stress_pa"]=1.e8
    assert study.evaluate(receipt,changed,data["designs"],"manifold")["selected_status"]=="observed_failure"
    assert receipt==study.freeze(dev,data["designs"],study.SCENARIOS["moderate"])
