import json
import pytest
from projects.manipulator import embodiment_development_task_structure as model
from projects.manipulator.embodiment_fixture_gravity import knot


def test_matched_beam_loads_and_missing_endpoint_states():
    path=model.model.DATA/"embodiment-development-task-structure-v1.json"
    doc=json.loads(path.read_text())
    assert doc.pop("content_sha256")==model.model._digest(doc)==model.study()["content_sha256"]
    selected=model.geom.task.postures.prior.load(*model.geom.SOURCE)
    for case,source in zip(doc["cases"],selected["cases"],strict=True):
        arm=model.model._changed_forearm_length(model.model.build_arm(),case["forearm_change_m"])
        for role in ("selected","original"):
            rows=case[role]["rows"]
            assert [r["step"] for r in rows if r["effective"] is None]==[0,27]
            assert case[role]["geometry_passing_samples"]==(28 if role=="selected" else 0)
            assert all(r["effective"]["projection_error_nm"]<=1e-8 for r in rows[1:-1])
        for i in (0,13,27):
            static=knot(arm,source["rollout"][i]["q_rad"],0.,[0.,0.,0.])
            beam=case["selected"]["rows"][i]["gravity"]
            assert beam["peak_stress_pa"]==pytest.approx(static["extreme_root_normal_stress_pa"])
            assert beam["tip_displacement_m"]==pytest.approx(static["tip_transverse_deflection_m"])
