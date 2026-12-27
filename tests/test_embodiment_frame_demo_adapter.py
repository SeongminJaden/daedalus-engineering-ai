import numpy as np
import pytest
from projects.manipulator import embodiment_frame_demo_adapter as study


def test_affine_points_and_translation_free_delta():
    raw=dict(tool_m=[.3,.4,.5],goal_m=[.3,.5,.5],label_m=[0,.1,0])
    rec=study.encode_record(raw,study.TEST_FRAME)
    np.testing.assert_allclose(rec["command_delta"],[100.,0.,0.])
    for v,key in zip(study.decode(rec,study.TEST_FRAME),("tool_m","goal_m","label_m"),strict=True):
        np.testing.assert_allclose(v,raw[key])
    with pytest.raises(ValueError):
        study.decode(rec,study.TRAIN_FRAME)
    with pytest.raises(ValueError):
        study.frame(dict(study.TEST_FRAME,rotation=np.diag([-1,1,1])))


def test_control_and_abstention():
    d=study.report()
    assert d["training_count"]==12 and len(d["evaluation"])==18
    assert d["coverage"]==dict(hull=0,radial=18)
    assert all(r["errors_m"]["radial"]<1e-12 and r["physical_outcome"] is None for r in d["evaluation"])
    assert all(v is None for v in study.predict(d["model"],[0,0,0],[300,0,0],study.TEST_FRAME).values())
    d["model"]["body"]["gain"]=2
    with pytest.raises(ValueError,match="seal"):
        study.predict(d["model"],[0,0,0],[0,0,0],study.TEST_FRAME)
