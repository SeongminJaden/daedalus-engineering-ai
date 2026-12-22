import json
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, position_jacobian
from projects.manipulator import embodiment_development_payload_screen as model


def test_static_increment_reproduction_and_missing_endpoints():
    doc=json.loads((model.prior.model.DATA/"embodiment-development-payload-screen-v1.json").read_text())
    assert doc.pop("content_sha256")==model.prior.model._digest(doc)==model.study()["content_sha256"]
    source=model.prior.geom.task.postures.prior.load(*model.basis.SOURCE)
    for case,control in zip(doc["cases"],[c for c in source["cases"] if c["wall_mm"]==4],strict=True):
        assert [r["step"] for r in case["rows"] if r["effective"] is None]==[0,27]
        assert len(case["rows"])==28
        arm=model.prior.model._changed_forearm_length(model.prior.model.build_arm(),case["forearm_change_m"])
        for row,tick in zip(case["rows"],control["rollout"],strict=True):
            q=tick["q_rad"]
            tcp=forward_kinematics(arm,q).tool_position()
            expected=-position_jacobian(arm,q,point_world=tcp).T@(.25*gravity_vector())
            delta=np.subtract(row["gravity"][1]["torque_nm"],row["gravity"][0]["torque_nm"])
            np.testing.assert_allclose(delta,expected,atol=1e-12)
