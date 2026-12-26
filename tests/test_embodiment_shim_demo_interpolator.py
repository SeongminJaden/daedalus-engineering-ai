from copy import deepcopy
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_shim_demo_interpolator as study


def test_archived_regeneration_and_heldout_denominator():
    report=study.audit()
    assert study.dataset.encoded(report).encode()==study.ARCHIVE.read_bytes()
    a,b=report["results"]
    assert a["wall_mm"]=="4.0" and a["marks"] is None
    assert b["wall_mm"]=="4.1" and len(b["marks"])==2
    for k,count in [("original",0),("rotated",1)]:
        predictions=[m["predictions"][k] for m in b["marks"]]
        assert sum(p["status"]=="issued" for p in predictions)==count
        assert predictions[0]["command_m"] is None and predictions[0]["goal_error_m"] is None
    assert report["adapter_tracking"] is None


def test_model_reload_and_barycentric_witness():
    report=json.loads(study.ARCHIVE.read_bytes())
    model=report["models"]["rotated"]
    mark=report["results"][1]["marks"][1]
    tool,goal=mark["request"]["tool_xyz"],mark["request"]["goal_xyz"]
    p=study.infer(model,tool,goal)
    assert p==mark["predictions"]["rotated"]
    w=np.asarray(p["weights"])
    assert np.min(w)>=-1.e-10 and sum(w)==pytest.approx(1.)
    v=np.array(model["body"]["observations_m"])[p["simplex"]]
    np.testing.assert_allclose(w@v,np.subtract(goal,tool),atol=1.e-14)
    y=np.array(model["body"]["actions_m"])[p["simplex"]]
    np.testing.assert_allclose(tool+w@y,p["command_m"],atol=1.e-14)
    model["body"]["actions_m"][0][0]=1.
    with pytest.raises(ValueError,match="digest"):
        study.infer(model,tool,goal)


def test_entire_family_excluded_even_if_resealed():
    train=deepcopy(study.load_train())
    train["episodes"][0]["task"].update(split="held_out",family="shim_carrier")
    train["content_sha256"]=study.dataset.digest({k:v for k,v in train.items() if k!="content_sha256"})
    with pytest.raises(ValueError,match="split or family"):
        study.fit(train,True)
    rotations=study.rotations(True)
    assert len({tuple(r.ravel()) for r in rotations})==24
    assert all(round(np.linalg.det(r))==1 for r in rotations)
