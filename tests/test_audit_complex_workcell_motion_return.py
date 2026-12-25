import pytest

from scripts import audit_complex_workcell_motion_return as study
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def test_source_and_frozen_control():
    animated, frozen = build()
    a = study.audit(animated)["tracks"]
    b = study.audit(frozen)["tracks"]
    assert all(r["max_error_mm"] == 0 for r in a.values())
    assert all(r["status"] == "static_without_channel" for r in b.values())
    assert all(r["max_error_mm"] == pytest.approx(30) for r in b.values())


def test_renamed_target_is_unresolved():
    animated, _ = build()
    doc, data = parse(animated)
    next(n for n in doc["nodes"] if n.get("name")=="pin-00-0")["name"] = "renamed"
    result = study.audit(encode(doc, data))["tracks"]
    assert result["pin-00-0"]["status"] == "unresolved_correspondence"
    assert result["pin-01-0"]["max_error_mm"] == 0


def test_multiple_clips_rejected():
    animated, _ = build()
    doc, data = parse(animated)
    doc["animations"].append(doc["animations"][0])
    with pytest.raises(ValueError, match="Multiple clips"):
        study.audit(encode(doc, data))
