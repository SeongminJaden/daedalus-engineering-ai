import hashlib

import numpy as np
import pytest

from scripts import prepare_complex_workcell_motion as study
from scripts.prepare_animated_slide import parse


def test_animated_workcell_preserves_source_meshes_and_buffers():
    animated, frozen = study.build()
    a, ab = parse(animated)
    f, fb = parse(frozen)
    assert ab[:len(fb)] == fb
    assert a["meshes"] == f["meshes"] and a["nodes"] == f["nodes"]
    assert len(a["scenes"][0]["nodes"]) == len(f["scenes"][0]["nodes"])
    assert not f.get("animations")
    assert len(a["animations"]) == 1 and len(a["animations"][0]["channels"]) == 2
    for sampler in a["animations"][0]["samplers"]:
        times = a["accessors"][sampler["input"]]
        assert times["type"] == "SCALAR" and times["min"] == [0.] and times["max"] == [1.]
    assert hashlib.sha256(frozen).hexdigest() == study.SHA


def test_staggered_motion_and_interpolation():
    animated, _ = study.build()
    a = study.sample(animated, .125)
    b = study.sample(animated, .5)
    c = study.sample(animated, .875)
    assert a["pin-00-0"][1] == pytest.approx(.015)
    assert a["pin-01-0"][1] == 0
    assert b["pin-00-0"][1] == pytest.approx(.03)
    assert b["pin-01-0"][1] == pytest.approx(.03)
    assert c["pin-00-0"][1] == 0
    assert c["pin-01-0"][1] == pytest.approx(.015)
    with pytest.raises(ValueError):
        study.sample(animated, np.nan)


def test_source_hash_gate(tmp_path, monkeypatch):
    path = tmp_path / "changed.glb"
    path.write_bytes(b"changed")
    monkeypatch.setattr(study, "SOURCE", path)
    with pytest.raises(ValueError, match="Unexpected workcell"):
        study.build()
