import numpy as np
import trimesh

from scripts import review_label_roll_surface_gap as study
from scripts.prepare_animated_slide import encode, parse


def test_directed_gap_has_world_space_witness():
    plane = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], process=False)
    shift = np.array([.2, .2, .002])
    witness = study.directed_gap(plane, plane, shift, np.zeros(3))
    assert abs(witness["distance_mm"] - 2) < 1e-9
    assert np.linalg.norm(np.array(witness["point_m"]) - witness["closest_m"]) == .002


def test_shifted_jaw_changes_sampled_surface_gap():
    same = study.compare(study.build())
    changed = study.compare(study.shifted_jaw_control())
    assert same["status"] == changed["status"] == "compared"
    right = study.JAWS[1]
    minimum = lambda r: min(x["distance_mm"] for x in r["candidate"][right])
    assert .99 < minimum(same) < 1.01
    assert minimum(changed) < .1
    doc, data = parse(study.build())
    doc["animations"].append(doc["animations"][0])
    assert study.compare(encode(doc, data))["status"] == "unresolved"


def test_receipt_binding_precedes_surface_review():
    from scripts.review_label_roll_texture_receipt import review
    from tests.test_label_roll_texture_receipt import bound
    source = study.build()
    receipt = bound(source, "web")
    receipt["output_sha256"] = "0" * 64
    import pytest
    with pytest.raises(ValueError):
        review(receipt, source, "web", surface_gap=True)
