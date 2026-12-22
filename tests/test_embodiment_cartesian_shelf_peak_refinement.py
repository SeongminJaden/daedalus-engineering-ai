import copy
import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_cartesian_shelf_peak_refinement as study


def report():
    return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-peak-refinement-v1.json").read_bytes())


def test_sample_peaks_clock_and_feedback_lineage():
    r = report()
    base = study.structure.base
    parent = base.retime.policy.segments.load(*study.SOURCE)
    c, = (c for c in parent["cases"] if c["forearm_delta_m"] == .02 and c["policy"] == "clone")
    old, = (t for t in c["trials"] if t["multiplier"]==2)
    assert r["sources"][study.SOURCE[0]]==study.SOURCE[1]
    assert r["case"]["reference_sha256"] == c["reference_sha256"] and r["case"]["design_sha256"] == c["design_sha256"]
    assert [x["plant_hz"] for x in r["comparisons"]] == [400,800,1600]
    for compact, src in zip(r["comparisons"][:2],old["runs"],strict=True):
        assert {k:v for k,v in compact.items() if k!="sample_count"} == {k:v for k,v in src.items() if k!="samples"}
        assert compact["sample_count"] == len(src["samples"])
    refined = dict(r["comparisons"][-1],samples=r["refined_samples"])
    study.verify_peaks(refined)
    fb = r["refined_feedback"]
    assert base.retime.policy.learned.bc._digest(fb) == refined["source_run_sha256"]
    assert [cmd["time_s"] for cmd in fb["commands"]] == base.command_times(2*r["segment_s"])
    assert r["changes"] == [study.differences(a,b) for a,b in zip(r["comparisons"],r["comparisons"][1:])]
    for compare in r["comparisons"]:
        assert compare["failure"] is None and [s["passes"] for s in compare["sites"]] == [True,False,False]
        for key in study.METRICS:
            assert (compare["peaks"][key]["time_s"],compare["peaks"][key]["side"]) == (.025,"right")
    for key in study.METRICS:
        coarse, fine = [abs(pair["metrics"][key]["value_change"]) for pair in r["changes"]]
        assert 0 < fine < coarse
    altered = copy.deepcopy(refined)
    altered["peaks"]["peak_stress_pa"]["side"] = "left"
    with pytest.raises(ValueError,match="witness"):
        study.verify_peaks(altered)
    assert all(v is None for v in study.differences(refined,{**refined,"failure":{"status":"stop"}})["metrics"].values())


def test_reconstruct_refined_peak_from_archived_switch_state_and_torque():
    r = report()
    base = study.structure.base
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),r["case"]["forearm_delta_m"])
    beam = study.structure.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    for metric in study.METRICS:
        w = r["comparisons"][-1]["peaks"][metric]
        cmd, = (c for c in r["refined_feedback"]["commands"] if c["time_s"]==w["time_s"])
        q,v,tau = map(np.asarray,(w["q_rad"],w["qd_rad_s"],cmd["applied_nm"]))
        a = base.fb.forward_dynamics(arm,q,v,tau,2700.)
        np.testing.assert_allclose(a,w["qdd_rad_s2"],rtol=0,atol=1e-12)
        result,residual = study.structure.response(arm,(beam["length_m"],beam["ei_y_nm2"],beam["ei_z_nm2"]),elbow,q,v,a,tau)
        assert residual < 1e-8 and result[metric] == pytest.approx(w[metric],rel=1e-12)
