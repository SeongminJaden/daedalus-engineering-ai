import json

import pytest

from scripts import workcell_paired_yaw as paired


def test_identity_and_reference():
    r = paired.study((paired.ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    archived = json.loads((paired.ROOT/"workcell-paired-yaw-v1.json").read_bytes())
    for key in ("axes_sha256","reference_index","source_sha256","collision_sha256"):
        assert r[key] == archived[key]
    for trial, replay in zip(r["cases"], archived["cases"], strict=True):
        assert trial["angle_urad"] == replay["angle_urad"]
        for name, control in trial["comparisons"].items():
            assert control["min_gap_change_um"] == 0
            assert not control["lost"] and not control["gained"]
            case = replay["comparisons"][name]
            assert control["source_clear"] == case["source_clear"]
            assert case["visual_clear"] == case["source_clear"]-len(case["lost"])+len(case["gained"])
            assert not set(case["lost"]).intersection(case["gained"])


def test_mismatched_axes_fail_closed(monkeypatch):
    original = paired.registration
    calls = []
    def changed(raw, candidate):
        result = original(raw, candidate)
        if calls:
            result.axes[0,0] += 1e-6
        calls.append(True)
        return result
    raw = (paired.ROOT/"complex-workcell-001.glb").read_bytes()
    monkeypatch.setattr(paired,"registration",changed)
    with pytest.raises(ValueError, match="collision axes"):
        paired.study(raw, candidate=True)


def test_yaw_can_gain_and_lose_at_once():
    d = json.loads((paired.ROOT/"workcell-paired-yaw-v1.json").read_bytes())
    case = d["cases"][-1]["comparisons"]["yaw"]
    assert (case["source_clear"],case["visual_clear"]) == (30,20)
    assert len(case["lost"]) == 12 and len(case["gained"]) == 2
