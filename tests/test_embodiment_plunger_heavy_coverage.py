import math
import pytest


def test_own_release_independent_support_witness(monkeypatch):
    from projects.manipulator import embodiment_plunger_heavy_coverage as study
    def forbidden(*args,**kwargs):
        pytest.fail("Abstention triggered physical evaluation")
    monkeypatch.setattr(study.sim.source.radial.bc,"solve_position",forbidden)
    monkeypatch.setattr(study.cap.loaded,"movement",forbidden)
    report = study.audit()
    control = study.io.pinned(study.coverage.PLUNGER)
    heavy = study.io.pinned(study.cap.previous.CONTROL)
    assert report["release_sha256"] == study.io.digest(heavy["release"]) != control["protocol"]["release_sha256"]
    assert report["start_shift_m"] == math.dist(report["tool_m"],control["tool_m"]) > 0
    assert report["training_delta_gap_lower_m"] == control["training_delta_gap_m"]-report["start_shift_m"] > .004
    facets = study.io.pinned(study.cap.indicator.MODEL)["model"]["body"]["facets"]
    delta = [g-t for g,t in zip(report["goal_m"],report["tool_m"])]
    margin = max(sum(a*b for a,b in zip(f[:3],delta))+f[3] for f in facets)
    assert report["action"]["margin_m"] == pytest.approx(margin) and margin > 0
    assert report["status"] == "abstained" and report["assessment"]["metrics"] is None
    assert (report["coverage_lower"],report["coverage_upper"]) == (1,1)


def test_no_borrowed_release(monkeypatch):
    from projects.manipulator import embodiment_plunger_heavy_coverage as study
    original = study.cap.verify_release
    def substitute(doc):
        original(doc)
        return study.io.pinned(study.cap.NOMINAL)["release"]
    monkeypatch.setattr(study.cap,"verify_release",substitute)
    with pytest.raises(ValueError,match="release or plant"):
        study.audit()
