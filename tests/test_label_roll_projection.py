from scripts.prepare_animated_slide import encode, parse
from scripts import review_label_roll_projection as study
from tests.test_label_roll_texture_receipt import bound
from scripts import review_label_roll_texture_receipt as receipt


def peak(result):
    return max(r["max_error_px"] for rows in result["views"].values() for r in rows)


def test_motion_shift_changes_pinhole_projection():
    identity = study.compare(study.build())
    shifted = study.compare(study.shifted_motion_control())
    assert identity["status"] == shifted["status"] == "compared"
    assert peak(identity) < .001
    assert peak(shifted) > 20
    assert all(r["registered"] == 32 for rows in shifted["views"].values() for r in rows)


def test_frozen_motion_and_unsupported_contract():
    doc, data = parse(study.build())
    doc["animations"].append(doc["animations"][0])
    assert study.compare(encode(doc, data))["status"] == "unresolved"
    doc.pop("animations")
    assert peak(study.compare(encode(doc, data))) > 1


def test_projection_is_bound_to_receipt():
    import pytest

    source = study.build()
    r = bound(source, "web")
    assert receipt.review(r, source, "web", projection=True)["projection"]["status"] == "compared"
    r["output_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        receipt.review(r, source, "web", projection=True)
