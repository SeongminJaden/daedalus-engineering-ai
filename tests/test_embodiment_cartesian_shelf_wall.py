import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_cartesian_shelf_wall as study


def report():
    return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-wall-v1.json").read_bytes())


def test_design_geometry_hash_and_exact_control_reuse():
    r = report()
    load = study.base.retime.policy.segments.load
    src = load(*study.refinement.SOURCE)
    catalog = next(c for c in load(*study.CATALOG)["cases"] if c["forearm_change_m"]==.02)
    c, = (c for c in src["cases"] if c["record_id"]==r["record_id"] and c["policy"]=="clone")
    assert r["sources"][study.refinement.SOURCE[0]]==study.refinement.SOURCE[1]
    assert r["sources"][study.CATALOG[0]]==study.CATALOG[1]
    assert r["reference_sha256"]==c["reference_sha256"] and r["base_design_sha256"]==c["design_sha256"]
    for wall,design in zip(r["walls"],catalog["walls"],strict=True):
        t=wall["wall_mm"]*.001
        beam=wall["beam"]
        area=.05*.07-(.05-2*t)*(.07-2*t)
        assert wall["design_sha256"]==design["design_sha256"]
        assert beam["mass_kg"]==pytest.approx(beam["length_m"]*2700.*area)
        assert wall["inertia_com_kg_m2"]==design["inertia_com_kg_m2"]
    baseline=r["walls"][0]
    assert baseline["wall_mm"]==4
    for row,original in zip(baseline["runs"],c["trials"][0]["runs"],strict=True):
        assert row["source"]=="archived_4mm" and row["structural_sha256"]==study.digest(original)
        assert row["peaks"]==original["peaks"] and row["feedback_sha256"]==original["source_run_sha256"]


def test_frozen_deadlines_and_thin_wall_peak_load_witnesses():
    r = report()
    bc = study.base.retime.policy.learned.bc
    ref = bc._changed_forearm_length(bc.build_arm(),.02)
    for wall in r["walls"]:
        arm = study.section_arm(ref,(50,70,wall["wall_mm"]))
        for run in wall["runs"]:
            assert [s["time_s"] for s in run["sites"]] == [i*r["segment_s"] for i in range(3)]
            assert run["passes_all"] == all(s["passes"] is True for s in run["sites"])
            assert run["failure"] is None and run["clipped_commands"]==0
            p = wall["beam"]
            for metric,w in run["peaks"].items():
                q,v,tau=map(np.array,(w["q_rad"],w["qd_rad_s"],w["applied_nm"]))
                a=study.base.fb.forward_dynamics(arm,q,v,tau,2700.)
                np.testing.assert_allclose(a,w["qdd_rad_s2"],rtol=0,atol=1e-11)
                elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
                result,error=study.structure.response(arm,(p["length_m"],p["ei_y_nm2"],p["ei_z_nm2"]),elbow,q,v,a,tau)
                assert result[metric]==pytest.approx(w[metric],rel=1e-12) and error<1e-8
