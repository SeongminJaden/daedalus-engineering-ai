import pytest

from scripts import review_label_roll_scale as scale
from scripts import review_label_roll_texture_receipt as receipt_review
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import build
from tests.test_label_roll_texture_receipt import bound


def test_scale_and_local_change_are_separated():
    identity = scale.compare(build())
    doubled = scale.compare(scale.control("scale"))
    shifted = scale.compare(scale.control("translation"))
    jaw = scale.compare(scale.control("jaw"))
    assert identity["status"] == shifted["status"] == "consistent_distances"
    assert shifted["centroid_shift_m"][scale.NAMES[0]] == pytest.approx(.1)
    assert doubled["status"] == "shared_scale_change"
    assert doubled["median_scale"] == pytest.approx(2)
    assert jaw["status"] == "local_or_nonuniform_change"


def test_missing_anchor_is_unresolved():
    doc, data = parse(build())
    node, = [n for n in doc["nodes"] if n.get("name") == scale.NAMES[0]]
    node["name"] = "unknown"
    assert scale.compare(encode(doc, data))["status"] == "unresolved"


def test_receipt_binding_precedes_scale_review():
    candidate = scale.control("scale")
    receipt = bound(candidate, "web")
    result = receipt_review.review(receipt, candidate, "web", scale=True)
    assert result["scale"]["status"] == "shared_scale_change"
    receipt["output_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        receipt_review.review(receipt, candidate, "web", scale=True)
