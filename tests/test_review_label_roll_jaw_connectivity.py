import pytest
import trimesh
import numpy as np
from scripts import review_label_roll_jaw_connectivity as review
from scripts import review_label_roll_motion_receipts as paired
from tests.test_review_label_roll_motion_receipts import inputs_for_test


def test_split_jaw_preserves_identity_but_loses_connectivity():
    result = review.controls()
    assert not result["identity"]["disconnected"]
    split = result["split"]
    assert split["source"]["components"] == 1
    assert split["candidate"]["components"] == 2 and split["disconnected"]
    assert split["candidate"]["adjacent_x_gaps_mm"][0] == pytest.approx(.5001, abs=.0002)


def test_welded_seams_and_empty_mesh():
    box = trimesh.creation.box()
    separated = trimesh.Trimesh(vertices=box.triangles.reshape(-1,3),
                                faces=np.arange(len(box.faces)*3).reshape(-1,3), process=False)
    assert review.components(separated)["components"] == 1
    with pytest.raises(ValueError):
        review.components(trimesh.Trimesh())


def test_paired_connectivity_keeps_receipt_binding():
    result = paired.compare(*inputs_for_test(), jaw_connectivity=True)
    assert result["jaw_connectivity"]["web"]["status"] == "compared"
    assert not result["jaw_connectivity"]["web"]["disconnected"]
    args = inputs_for_test()
    args[3]["settings_sha256"] = "0"*64
    assert "jaw_connectivity" not in paired.compare(*args, jaw_connectivity=True)
