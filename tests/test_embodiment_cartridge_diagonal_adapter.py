import itertools
import math
import numpy as np
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cartridge_diagonal_adapter
    return embodiment_cartridge_diagonal_adapter


def test_training_only_fit_and_integrity(study):
    old = study.io.pinned(study.source.base.ADAPTER)["model"]
    train = study.io.pinned(study.source.base.adapter.TRAIN)
    model = study.fit(train["train_rows"], old)
    assert model["body"]["parent_sha256"] == old["sha256"]
    new = model["body"]["added"]
    signs = {tuple(np.sign(r["delta_m"])) for r in new}
    assert signs == {d for d in itertools.product((-1, 0, 1), repeat=3) if d.count(0) == 1}
    assert all(math.isclose(np.linalg.norm(r["delta_m"]), old["body"]["radius_m"]) for r in new)
    train["train_rows"][0]["label_m"][1] += .001
    with pytest.raises(ValueError, match="training"):
        study.fit(train["train_rows"], old)
    excluded = dict(status="excluded_spacing", command_m=None)
    assert study.extend(model, excluded, [0.,0.,0.], [.01,.01,0.]) == excluded
    model["body"]["matrix"][0][0] += .1
    with pytest.raises(ValueError, match="Changed frozen model"):
        study.extend(model, excluded, [0.,0.,0.], [.01,.01,0.])


def test_fixed_fresh_and_reused_denominators(study):
    d = study.audit()
    assert d["model"]["sha256"] == "bfbbd97a9f8baace6d6b08c337e98e02a76db19b7273bbc885011122cd8db32e"
    assert d["fixture_sha256"] == "038efda858c89ec4915f85d3c94eaff49c5b3feaffe1f9a7b2f834a3a7962790"
    assert [r["goal_m"] for r in d["fresh_authored"]] == [[.448,.191,.040],[.458,.201,.036]]
    old, added = d["fresh_authored"]
    assert old["parent"] == old["adapted"] and old["status"] == "issued"
    assert added["parent"]["command_m"] is None and added["adapted"]["branch"] == "cube_face_diagonal"
    assert added["command_error_m"] < 1e-12
    assert [r["status"] for r in d["reused_dowel"]] == ["issued", "abstained"]
    assert d["reused_dowel"][1]["adapted"]["margin_m"] > 0
    for r in d["fresh_authored"] + d["reused_dowel"]:
        assert min(r["spacing"].values()) >= d["spacing_limit_m"]
        assert r["physical"] is None
