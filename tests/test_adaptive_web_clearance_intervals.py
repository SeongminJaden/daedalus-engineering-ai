import json
from pathlib import Path

import numpy as np
import pytest

from scripts.adaptive_web_clearance_intervals import audit, classify_interval, compare
from scripts.bind_beta_evidence_receipt import bind
from scripts.prepare_complex_workcell_motion import build
from tests.test_bind_beta_evidence_receipt import fixture


def test_bounds_contain_analytic_distance_and_reject_invalid():
    for offset in (-2., 0., .2, 1., 4.):
        values = np.abs(np.linspace(0, 2, 101)-offset)
        lo, hi, state = classify_interval(values[0], values[-1], 2., .5)
        assert lo <= values.min()+1e-9 and hi >= values.max()-1e-9
        if state == "above":
            assert values.min() > .5
        if state == "at_or_below":
            assert values.max() <= .5
    with pytest.raises(ValueError):
        classify_interval(1, 3, .1, .5)
    with pytest.raises(ValueError):
        classify_interval(0, 0, 0, float("nan"))


def test_archive_refinement_and_packet_binding():
    source, _ = build()
    result = audit(source)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-adaptive-clearance-v1.json"
    assert result == json.loads(path.read_text())
    assert result["interval_counts"]["unresolved"] > 0
    assert result["interval_counts"]["above"] > 0
    assert result["evaluations"] <= 160
    assert compare(source)["status"] == "measured"
    with pytest.raises(ValueError):
        audit(source, max_depth=5)
    p, receipt = fixture()
    p["adaptive_clearance"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="measured")
    with pytest.raises(ValueError, match="Adaptive clearance"):
        bind(p, receipt, "a"*64, "web")
    p["adaptive_clearance"].update(supplied_sha256="b"*64, status="unresolved")
    assert "local_adaptive_clearance_unresolved" in bind(p, receipt, "a"*64, "web")["blockers"]


def test_motion_packet_binds_adaptive_screen():
    from scripts.build_web_motion_evidence import packet

    source, _ = build()
    evidence = packet(source, .1, 1., adaptive_clearance=True)
    assert evidence["adaptive_clearance"]["status"] == "measured"
    assert evidence["adaptive_clearance"]["supplied_sha256"] == evidence["supplied_sha256"]
