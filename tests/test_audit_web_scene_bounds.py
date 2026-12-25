import pytest

from scripts.audit_web_scene_bounds import compare
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_occlusion_workcell import SCREEN, prepare


def test_world_bounds_detect_a_moved_screen():
    source, _ = prepare()
    doc, data = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == SCREEN]
    node["translation"][0] += .002
    report = compare(encode(doc,data), .1)
    assert list(report["changed_nodes"]) == [SCREEN]
    assert report["changed_nodes"][SCREEN]["max_axis_error_mm"] == pytest.approx(2)
    assert not report["missing_nodes"]


def test_identity_and_invalid_tolerance():
    source, _ = prepare()
    assert not compare(source)["changed_nodes"]
    with pytest.raises(ValueError,match="tolerance"):
        compare(source,float("nan"))
