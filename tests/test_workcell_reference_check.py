import json

import numpy as np
import pytest

from scripts.workcell_reference_check import ROOT, classify, study


def test_farthest_command_and_guard_band():
    commands = np.array([[0.,0.],[30e-6,0.]])
    assert classify(commands, np.zeros(2), 5) == "either_blocked"
    assert classify(commands, np.zeros(2), 10) == "inconclusive"
    assert classify(commands, np.array([15e-6,0]), 0) == "both_clear"
    assert classify(commands, np.array([15e-6,0]), 2) == "inconclusive"
    with pytest.raises(ValueError):
        classify(commands, np.zeros(2), -1)


def test_independent_reference_resolves_common_offset():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert report["source"] == report["visual"]
    assert all(len(s["both_clear"]) == 20 for s in report["source"])
    assert len(report["shared_shift"][2]["additional_over_diagonal"]) == 20
    assert len(report["shared_shift"][3]["inconclusive"]) == 20


def test_definitive_labels_agree_with_independent_collision_scores():
    report = json.loads((ROOT/"workcell-reference-check-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-diagonal-check-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    truth = {r["target"]:r["either_blocked"] for r in prior["visual"]["rows"]}
    unknown = set()
    for row in report["visual"]:
        assert set(row["both_clear"]+row["either_blocked"]+row["inconclusive"]) == set(truth)
        assert all(truth[k] for k in row["either_blocked"])
        assert all(not truth[k] for k in row["both_clear"])
        assert unknown <= set(row["inconclusive"])
        unknown = set(row["inconclusive"])
