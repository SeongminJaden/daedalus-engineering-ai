import copy
import numpy as np
import pytest
from projects.manipulator import embodiment_frozen_cartesian_regression as study


def test_supervised_response_and_support():
    rows,h,_=study.training(study.fmt.ROOT)
    model=study.fit(rows,h)
    alternate=copy.deepcopy(rows)
    for r in alternate:
        x,y,z=r["label_m"]
        r["label_m"]=[y,-x,z]
    other=study.fit(alternate,[study.fmt.digest(alternate)])
    pred=study.predict(model,[.02,.03,0])
    np.testing.assert_allclose(study.predict(other,[.02,.03,0]),[pred[1],-pred[0],pred[2]],atol=1e-11)
    assert study.predict(model,[.5,0,0]) is None
    model["body"]["weights_m"][0][0]+=.1
    with pytest.raises(ValueError,match="seal"):
        study.predict(model,[0,0,0])


def test_eval_labels_cannot_change_fit(monkeypatch):
    original=study.report()
    original_load=study.adapter.load
    def masked(root,ref,key):
        rows,teacher=original_load(root,ref,key)
        if ref==study.adapter.TEST:
            rows=[dict(r,label_m=[0.,0.,0.]) for r in rows]
        return rows,teacher
    monkeypatch.setattr(study.adapter,"load",masked)
    changed=study.report()
    assert original["model"]==changed["model"]
    assert original["groups"]["cap_curriculum"]["summary"]!=changed["groups"]["cap_curriculum"]["summary"]
    assert original["groups"]["drain_collar"]["summary"]["hull"]["abstained"]==1
    assert all(g["summary"]["regression"]["issued"]==len(g["rows"]) for g in original["groups"].values())


def test_training_overlap_masks_all_methods():
    rows,h,base=study.training(study.fmt.ROOT)
    result=study.score(study.fit(rows,h),base,rows,rows[0])
    assert not result["eligible"] and all(v is None for v in result["command_delta_m"].values())
