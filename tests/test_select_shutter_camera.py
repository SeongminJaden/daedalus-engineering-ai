import copy
import json
from pathlib import Path

import pytest

from scripts.select_shutter_camera import select, audit


def reports():
    return {
        view: dict(view=view, source_sha256="source", interval_s=[0., 1.],
                   target="target", target_rays=20,
                   rays=[dict(target_hit=True, blocked_s=span) for _ in range(20)])
        for view, span in (("original", None), ("elevated", [0.2, 0.6]))
    }


def test_selection_and_coverage():
    r = reports()
    selected = select(r)
    assert selected["preferred_for_local_review"] == "original"
    assert selected["views"]["elevated"]["mean_shutter_fraction"] == pytest.approx(0.4)
    for v in r.values():
        v["rays"].pop()
        v["target_rays"] -= 1
    assert select(r)["preferred_for_local_review"] is None


def test_mismatched_and_invalid_intervals_rejected():
    r = reports()
    for key, value in (("source_sha256", "other"), ("interval_s", [0., 2.]),
                       ("target", "other"), ("view", "original")):
        broken = copy.deepcopy(r)
        broken["elevated"][key] = value
        with pytest.raises(ValueError):
            select(broken)
    r["elevated"]["rays"][0]["blocked_s"] = [-0.1, 0.5]
    with pytest.raises(ValueError):
        select(r)


def test_registered_views_match_recorded_selection():
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/shutter-camera-selection-v1.json").read_text())
    actual = audit()
    assert actual["source_sha256"] == recorded["source_sha256"]
    assert actual["preferred_for_local_review"] == recorded["preferred_for_local_review"]
    for view in ("original", "elevated"):
        assert actual["views"][view]["target_rays"] == recorded["views"][view]["target_rays"]
        assert actual["views"][view]["mean_shutter_fraction"] == pytest.approx(
            recorded["views"][view]["mean_shutter_fraction"])
