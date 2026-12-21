import json

import numpy as np

from scripts.workcell_binding_rays import ROOT, compare, study


def test_decoded_patterns_and_signed_changes():
    result = study()
    assert result == json.loads((ROOT / "workcell-binding-rays-v1.json").read_bytes())
    cases = result["cases"]
    assert cases["renamed"]["face"]["matched_names"] == 0
    assert cases["renamed"]["face"]["matched_depth"] == 9
    assert cases["renamed"]["edge"]["matched_depth"] == 4
    assert cases["removed_node"]["face"]["matched_depth"] == 0
    assert cases["removed_node"]["edge"]["depth_failures"] == [0, 3]
    shifted = cases["shift_x_100um"]
    assert shifted["face"]["matched_depth"] == shifted["face"]["matched_names"] == 9
    assert shifted["edge"]["depth_failures"] == [1, 3]
    changes = shifted["edge"]["height_change_mm"]
    assert changes[1] > 0 > changes[3]


def test_no_return_is_distinct_from_a_matching_label():
    names = np.array([["same"]])
    ref = (np.array([[1.]]), names)
    miss = (np.array([[-np.inf]]), names)
    face = compare([ref, ref], [miss, ref])["face"]
    assert face["missing_hits"] == 1 and face["matched_names"] == 0
    assert face["height_change_mm"] == [None]


def test_400_archive_uses_original_mesh_and_disagrees_only_on_inner_rays():
    record = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]
    cases = json.loads((ROOT / "workcell-binding-rays-400.json").read_bytes())["cases"]
    for key, label in (("job_400_input", "source"), ("job_400_output", "export")):
        assert cases[key]["sha256"] == record[label]["sha256"]
        assert cases[key]["face"]["matched_depth"] == 9
    assert cases["job_400_input"]["edge"]["matched_depth"] == 4
    assert cases["job_400_output"]["edge"]["depth_failures"] == [1, 2]
