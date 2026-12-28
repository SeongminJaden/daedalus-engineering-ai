import pytest

from scripts import audit_tag_turn_landmark as study


def test_pivot_translation_matches_center_control():
    source = study.tag.build()
    assert max(study.audit(source)["error_px"]) == 0
    result = study.audit(study.control.shifted(source, .003))
    expected = study.control.report()
    assert result["error_mm"] == pytest.approx(expected["center_error_mm"], abs=1e-9)
    assert result["error_px"] == pytest.approx(expected["projected_error_px"], abs=1e-9)


def test_step_has_stationary_center_but_moving_landmark():
    result = study.audit(study.channel.control.build()[0])
    assert max(result["error_px"][::2]) < 1e-9
    assert result["error_px"][3::2] == pytest.approx([10.066]*3, abs=.001)


def test_reject_unsupported_transform_and_missing_coordinate():
    source = study.tag.build()
    doc, raw = study.tag.parse(source)
    next(n for n in doc["nodes"] if n.get("name") == study.tag.TAG)["scale"] = [2, 1, 1]
    with pytest.raises(ValueError, match="hierarchy"):
        study.audit(study.tag.encode(doc, raw))
    with pytest.raises(ValueError, match="landmark"):
        study.trajectory(source, [2, 2])
