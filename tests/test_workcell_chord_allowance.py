import json

import pytest

from scripts.workcell_chord_allowance import ROOT, study


def test_identity_reproduces_the_two_source_cases():
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    archive = json.loads((ROOT/"workcell-chord-allowance-v1.json").read_bytes())
    assert not live["matches_web_400"] and archive["matches_web_400"]
    for original, copy, saved in zip(live["results"][:2], live["results"][2:], archive["results"][:2], strict=True):
        assert original == dict(copy, scene="source") == saved


def test_chord_reduction_and_prior_margin():
    previous = json.loads((ROOT/"workcell-yaw-allowance-v1.json").read_bytes())
    archive = json.loads((ROOT/"workcell-chord-allowance-v1.json").read_bytes())
    for key in ("visual_sha256", "source_sha256", "collision_sha256"):
        assert archive[key] == previous[key]
    for row, old in zip(archive["results"], previous["results"], strict=True):
        assert (row["scene"], row["original"]) == (old["scene"], old["original"])
        trial = old["cases"][1]["trials"][1]
        assert trial["direction_urad"] == 2
        assert row["original_margin_um"] == pytest.approx(trial["minimum_at_550mm_um"], abs=1e-9)
        assert row["minimum_um"] > .5 > row["next_minimum_um"] > row["original_margin_um"]
        assert row["command_limit_um"] <= row["clear_um"] < row["loss_um"] < row["command_limit_um"] + .01
        assert row["witness"]["margin_um"] == pytest.approx(.5, abs=1e-7)
        assert row["reduction_um"] == pytest.approx(row["original_chord_um"]-row["command_limit_um"])
