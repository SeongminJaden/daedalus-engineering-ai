from hashlib import sha256
import json

import pytest

from scripts.workcell_collision_layer import ROOT, ROSTER, build, compare, load, summarize


def test_identity_binding_and_archive():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    with pytest.raises(ValueError, match="digest"):
        compare(raw)
    report, blob = compare(raw, candidate=True)
    saved = json.loads((ROOT/"workcell-bushing-collision-v1.json").read_bytes())
    assert blob == (ROOT/"workcell-bushing-collision-v1.glb").read_bytes()
    assert saved["collision_sha256"] == sha256(blob).hexdigest()
    assert not report["matches_web_400"] and report["max_visual_center_shift_xz_um"] == 0
    assert report["collision_at_visual_box_axes"] == saved["collision"] == report["collision"]
    assert report["collision"]["closed_and_clear"] == 36


def test_offset_commands_and_missing_nodes():
    base = load((ROOT/"complex-workcell-001.glb").read_bytes())
    centers = {n:base.geometry[n].bounds.mean(axis=0) for n in ROSTER}
    key = "bushing-0-1"
    centers[key][0] += .00005
    assert summarize(base, centers)["closed_and_clear"] == 35
    centers[key][0] += .002
    with pytest.raises(ValueError, match="registration_review"):
        summarize(base, centers)
    base.geometry[key].vertices[0, 0] += .001
    with pytest.raises(ValueError, match="translated"):
        build(base)
    base.delete_geometry(key)
    with pytest.raises(ValueError, match="36"):
        summarize(base, centers)
