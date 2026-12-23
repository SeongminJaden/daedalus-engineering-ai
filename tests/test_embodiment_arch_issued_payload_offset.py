import json
from pathlib import Path
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
from projects.manipulator import embodiment_arch_issued_payload_offset as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-issued-payload-offset-v1.json"


def test_exact_regeneration_no_inference(monkeypatch):
    def reject(*args, **kwargs):
        raise AssertionError("No inference during archived action playback")
    monkeypatch.setattr(study.parent.prior.lineage.support.clone, "infer", reject)
    assert ARCHIVE.read_bytes() == (json.dumps(study.study(),indent=2,allow_nan=False)+"\n").encode()


def test_frame_projection_and_controls():
    fixed = study.parent.prior.lineage.support.grid.fixed
    prior = fixed.load(*study.SOURCE)
    result = json.loads(ARCHIVE.read_bytes())
    route = fixed.load(*study.parent.prior.lineage.support.grid.base.stock.SOURCE)
    base = fixed.load(*study.parent.SOURCE)
    abstentions = 0
    for p,old,reference in zip(result["pairs"],prior["pairs"],base["pairs"],strict=True):
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),p["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        for r,s,target in zip(p["rows"],old["rows"],reference["rows"],strict=True):
            if r["gate"] == "abstained":
                abstentions += 1
                assert r["scenarios"] is None
                continue
            q = np.asarray(target["trial"]["rows"][0]["retained_q_rad"])
            fk = forward_kinematics(arm,q)
            assert r["duration_s"] == s["duration_s"]
            assert [v["tool_local_com_m"][0] for v in r["scenarios"][1:]] == [-.05,-.025,0,.025,.05]
            for case in r["scenarios"]:
                mass = case["payload_kg"]
                com = case["tool_local_com_m"]
                if com[0] == 0:
                    control, = (v for v in s["scenarios"] if v["payload_kg"] == mass)
                    assert json.dumps(case["execution"]) == json.dumps(control["execution"])
                offset_point = transform_point(fk.tool,com)
                jac = position_jacobian(arm,q,point_world=offset_point)
                inertia,grav,velocity = study.dyn.point.point_terms(arm,q,np.zeros_like(q),mass,com)
                np.testing.assert_allclose(inertia,mass*jac.T@jac,rtol=0,atol=1e-15)
                np.testing.assert_allclose(grav,-jac.T@(mass*gravity_vector()),rtol=0,atol=1e-15)
                np.testing.assert_allclose(velocity,0,rtol=0,atol=1e-15)
                assert case["execution"]["max_elbow_residual_nm"] < 1e-8
    assert abstentions == 16
