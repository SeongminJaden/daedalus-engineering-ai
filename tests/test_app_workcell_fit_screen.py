import pytest

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.screen_app_workcell_fit import screen


def fixture():
    return dict(schema="daedalus.app_bound_workcell_pair.v1", status="declared_bound",
                comparison=dict(schema="daedalus.app_workcell_pair_review.v1", cases=[
                    dict(file=name, source_sha256=sha, output_sha256="a"*64,
                         unresolved_nodes=[], changed_decisions=0, maximum_absolute_delta_um=0.)
                    for name, sha in PINS.items()]))


def test_bound_pair_requires_both_sources_and_preserves_unknown():
    report = fixture()
    assert screen(report, 0)["status"] == "within_sampled_caps"
    case = report["comparison"]["cases"][1]
    case["unresolved_nodes"] = ["bushing-0-0"]
    assert screen(report, 1)["status"] == "unresolved"
    case["changed_decisions"] = 1
    assert screen(report, 1)["status"] == "failed"
    report["comparison"]["cases"].pop()
    with pytest.raises(ValueError, match="roster"):
        screen(report, 1)


def test_unbound_and_invalid_measurements():
    report = fixture()
    report["status"] = "review_required"
    assert screen(report, 1)["cases"] == []
    report = fixture()
    report["comparison"]["cases"][0]["maximum_absolute_delta_um"] = float("nan")
    with pytest.raises(ValueError):
        screen(report, 1)
    with pytest.raises(ValueError):
        screen(fixture(), -1)
