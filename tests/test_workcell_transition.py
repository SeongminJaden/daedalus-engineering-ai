import json

import pytest

from scripts.workcell_transition import ROOT, study, transitions


def test_identity_profile_and_control_at_cutoff():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not report["matches_web_400"]
    assert report["visual"] == report["source"]
    assert report["source"]["at_cutoff"]["drop"] == report["corrupt"]
    assert report["source"]["at_cutoff"]["gap_um"] == pytest.approx(16.958, abs=.001)


def test_jump_is_bracketed_without_assuming_a_zero():
    def jump(offset):
        return dict(offset_um=offset, clear=offset > .31, gap_um=8 if offset > .31 else -3, drop=None)
    change, = transitions(jump, [0, 1])
    assert change["before"]["offset_um"] <= .31 < change["after"]["offset_um"]
    assert change["before"]["gap_um"] == -3
    assert change["after"]["gap_um"] == 8


def test_export_matches_paired_witness_and_separates_jump_from_crossing():
    report = json.loads((ROOT/"workcell-transition-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-paired-commands-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    witness, = [c for c in prior["changes"] if all(c[k] == report[k] for k in ("target", "corrupt", "direction_xz"))]
    for name, lower, upper in (("source", 167.865, 249.993), ("visual", 102.892, 277.363)):
        profile = report[name]
        assert profile["at_cutoff"]["gap_um"] == pytest.approx(witness[name+"_gap_um"])
        entry, exit_, reject = profile["changes"]
        assert entry["before"]["offset_um"] == pytest.approx(lower, abs=.001)
        assert abs(entry["after"]["gap_um"]) < 1e-5
        assert exit_["before"]["offset_um"] == pytest.approx(upper, abs=.001)
        assert exit_["after"] == reject["after"]
        assert exit_["before"]["gap_um"] < -8 and exit_["after"]["gap_um"] > 7
        assert exit_["after"]["gap_um"] == pytest.approx(profile["forced_exclusion_gap_um"])
