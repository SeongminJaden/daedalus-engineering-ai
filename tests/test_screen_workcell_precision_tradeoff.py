import json

from scripts import screen_workcell_precision_tradeoff as study


def test_archived_control_and_unknown_are_not_passed():
    old = study.pinned_control()
    metrics = study.selection.select(study.selection.load(), 2.)["scores"][study.SOURCE]
    assert study.score(old, metrics[12], study.CAPS)["failures"] == [
        "ellipse_sign", "ellipse_metric", "camera_depth"]
    old["camera"] = dict(status="unresolved")
    assert study.score(old, metrics[12], study.CAPS)["status"] == "unknown"


def test_integrated_control_reproduces():
    result = study.audit()
    expected = json.loads((study.selection.ROOT / "complex-workcell-precision-tradeoff-v1.json").read_text())
    assert json.loads(json.dumps(result)) == expected
    assert result["selected_bits"] == 14
    assert result["scores"][14]["status"] == "pass"
