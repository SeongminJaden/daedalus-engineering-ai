import json
import numpy as np
from projects.manipulator import embodiment_development_payload_feedback as model


def test_reference_identity_matched_initial_state_and_first_request():
    prior=model.study_load.prior
    path=prior.model.DATA/"embodiment-development-payload-feedback-v1.json"
    data=json.loads(path.read_text())
    assert data.pop("content_sha256")==prior.model._digest(data)
    original=prior.geom.task.postures.prior.load(*model.study_load.basis.SOURCE)
    refs=next(c["rollout"] for c in original["cases"] if c["design_sha256"]==data["design_sha256"])
    assert data["reference_sha256"]==prior.model._digest(refs)
    arm=prior.model._changed_forearm_length(prior.model.build_arm(),.02)
    assert {(r["controller_payload_kg"],r["plant_hz"]) for r in data["runs"]}=={(m,h) for m in (0,.25) for h in (200,400)}
    for run in data["runs"]:
        assert run["plant_payload_kg"]==.25
        first=run["rows"][0]
        assert first["q_rad"]==refs[0]["q_rad"] and first["v_rad_s"]==[0.]*6
        a=np.array(refs[1]["interval_qdd_rad_s2"])
        q=np.array(first["q_rad"])
        v=np.zeros(6)
        request=np.array(first["command"]["requested_nm"])
        recovered=model.plant.acceleration(arm,q,v,request,2700.,delta=0.,payload_kg=run["controller_payload_kg"])
        np.testing.assert_allclose(recovered,a,atol=1e-9)
        assert all(max(map(abs,row["command"]["applied_nm"]))<=10 for row in run["rows"] if row["command"])
        assert run["completed"]==(run["failure"] is None)
