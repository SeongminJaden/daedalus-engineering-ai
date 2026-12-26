import json
import os
from pathlib import Path

import pytest

from scripts import audit_workcell_motion_return_quality as study
from scripts.prepare_animated_slide import encode, parse


def test_registered_source_is_supported():
    source, frozen = study.build()
    assert study.check_static_bushings(source) == study.static_view(source)
    assert study.check_static_bushings(frozen) == study.static_view(frozen)


def test_reject_animated_bushings_and_pin_rotation():
    source, _ = study.build()
    doc, data = parse(source)
    bushing = next(i for i, n in enumerate(doc["nodes"]) if n.get("name", "").startswith("bushing-"))
    clip = doc["animations"][0]
    clip["channels"].append(dict(sampler=0, target=dict(node=bushing, path="translation")))
    with pytest.raises(ValueError, match="Animated geometry"):
        study.check_static_bushings(encode(doc, data))
    clip["channels"][-1] = dict(sampler=0, target=dict(node=clip["channels"][0]["target"]["node"], path="rotation"))
    with pytest.raises(ValueError, match="Animated geometry"):
        study.check_static_bushings(encode(doc, data))


def test_reject_bushing_morph_targets():
    source, _ = study.build()
    doc, data = parse(source)
    node = next(n for n in doc["nodes"] if n.get("name", "").startswith("bushing-"))
    doc["meshes"][node["mesh"]]["primitives"][0]["targets"] = [{}]
    with pytest.raises(ValueError, match="bushing deformation"):
        study.check_static_bushings(encode(doc, data))


def test_controls_separate_motion_from_geometry():
    path = os.getenv("MOTION_QUALITY_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.controls()
    cases = report["cases"]
    assert cases["source"]["passed"]
    assert not cases["rounded12"]["geometry_pass"] and cases["rounded12"]["motion_pass"]
    assert cases["rounded14"]["passed"]
    assert cases["frozen"]["geometry_pass"] and not cases["frozen"]["motion_pass"]
    assert all(t["status"] == "static_without_channel" for t in cases["frozen"]["tracks"].values())
