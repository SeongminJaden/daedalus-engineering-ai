import hashlib

import numpy as np
import pytest

from projects.manipulator import embodiment_light_guide_axial_adapter as study


def test_sealed_adaptation_and_original_witness():
    d=study.audit()
    assert d["limiting_original_face"]==[0.,0.,1.,-.018]
    assert d["original"]["command_m"] is None and d["adapted"]["command_m"]==d["goal_m"]
    assert d["adapted"]["margin_m"]<0 and min(d["adapted"]["added_training_separation_m"].values())>.004
    assert d["physical"] is None and d["witness_command"] is None
    points=d["model"]["body"]["synthetic_equivalents"]
    assert len(points)==6 and len({tuple(r["delta_m"]) for r in points})==6
    assert all(np.isclose(np.linalg.norm(r["delta_m"]),np.sqrt(3)*.018) for r in points)
    assert hashlib.sha256(study.io.io.prior.encoded(d).encode()).hexdigest()==(
        "8edf5306373a4129e129553c42c622b2495e988fb5d15498d6ddbfe01235821c")


def test_abstention_spacing_and_issued_parent_preserved():
    d=study.audit()
    model,old=d["model"],d["original"]
    assert study.query(model,old,[0.,0.,0.],[0.,0.,.1],.004)["status"]=="abstained"
    added=model["body"]["synthetic_equivalents"][0]
    assert study.query(model,old,added["tool_xyz"],added["goal_m"],.004)["status"]=="excluded_spacing"
    issued={"command_m":[1.,0.,0.],"status":"issued"}
    assert study.query(model,issued,[0.,0.,0.],[1.,0.,0.],.004)==issued


def test_non_equivariant_label_blocks_augmentation_even_if_resigned():
    t=study.io.pinned(study.TRAIN)
    t["train_rows"][0]["label_m"][0]+=.001
    t["model"]["training_sha256"]=study.io.digest(t["train_rows"])
    with pytest.raises(ValueError,match="equivariance"):
        study.fit(t["train_rows"],t["model"])
