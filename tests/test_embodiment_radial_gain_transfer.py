import copy
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_radial_gain_transfer as study


def test_regeneration_and_split_controls():
    doc = study.audit()
    assert (json.dumps(doc, sort_keys=True, indent=2, allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()
    trained = doc["model"]["training_rows"]
    assert len({(r["task_id"],r["index"]) for r in trained}) == 12
    assert {r["family"] for r in trained} == {"terrace","dogleg"}
    arch, shelf = doc["rows"]
    assert [r["frozen_clone"]["clone_response"] for r in (arch,shelf)] == [None,None]
    assert arch["frozen_residual"]["status"] == "issued"
    assert arch["radial_policy"]["command_m"] == arch["goal_m"]
    assert shelf["frozen_residual"]["command_m"] is None
    assert shelf["radial_policy"]["command_m"] is None
    assert shelf["radial_policy"]["signed_radial_distance_m"] == pytest.approx(.03223846589437248)
    assert all(r["teacher_command"] is None and r["tracking_error_m"] is None for r in (arch,shelf))


def test_rotation_and_support_boundaries():
    m = {"support_m":[.01,.02],"knots_m":[.01,.02],"gains":[.8,1.2]}
    for axis in np.eye(3):
        for radius, gain in ((.01,.8),(.015,1),(.02,1.2)):
            d = axis*radius
            assert np.allclose(study.predict(m,np.zeros(3),d)["command_m"],gain*d)
        for r in (.00999,.02001):
            assert study.predict(m,np.zeros(3),axis*r)["command_m"] is None


def test_refuses_resigned_held_out_training_record():
    train = copy.deepcopy(study.previous.pinned(study.gate.data/study.bc.TRAIN,study.gate.prior.TRAIN_FILE_SHA))
    train["episodes"][0]["task"]["split"] = "held_out"
    train.pop("content_sha256")
    train["content_sha256"] = study.bc._digest(train)
    with pytest.raises(ValueError,match="training split"):
        study.fit(train)
