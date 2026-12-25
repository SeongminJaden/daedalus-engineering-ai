import pytest

from scripts.audit_web_pin_envelopes import compare
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def test_motion_and_frozen_controls():
    animated, frozen = build()
    good = compare(animated, .1)
    bad = compare(frozen, .1)
    assert all(r["status"] == "within_screen" for r in good["pins"].values())
    assert all(r["status"] == "outside_screen" for r in bad["pins"].values())
    assert all(r["max_bound_error_mm"] == pytest.approx(30) for r in bad["pins"].values())


def test_missing_geometry_is_unresolved():
    animated, _ = build()
    doc, data = parse(animated)
    node, = [n for n in doc["nodes"] if n.get("name") == "pin-00-0"]
    del node["mesh"]
    result = compare(encode(doc, data), .1)
    assert result["pins"]["pin-00-0"]["status"] == "unresolved"
    assert result["pins"]["pin-01-0"]["status"] == "within_screen"


def test_invalid_tolerance():
    with pytest.raises(ValueError):
        compare(b"", float("nan"))
