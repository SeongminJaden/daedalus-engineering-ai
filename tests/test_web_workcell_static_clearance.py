import json
from pathlib import Path

import numpy as np
import pytest

from scripts.audit_web_screen_clearance import triangle_gap
from scripts.audit_web_workcell_static_clearance import SurfaceTree, compare
from scripts.audit_web_single_pin_channel import drop_channel
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.bind_beta_evidence_receipt import bind
from tests.test_bind_beta_evidence_receipt import fixture


def test_tree_matches_exhaustive_triangle_distance_and_honors_budget():
    rng = np.random.default_rng(8)
    fixed = rng.normal(size=(70, 3, 3))
    moving = rng.normal(size=(3, 3, 3)) + [5, 0, 0]
    expected = min(triangle_gap(a, b) for a in moving for b in fixed)
    result = SurfaceTree(fixed).gap(moving)
    assert result["gap_mm"] == pytest.approx(expected * 1000)
    a = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
    assert SurfaceTree(np.concatenate([a + [0, 0, 1]] * 2)).gap(a, 1)["status"] == "unresolved"
    with pytest.raises(ValueError):
        SurfaceTree(np.empty((0, 3, 3)))


def test_real_source_archive_and_frozen_channel():
    source, _ = build()
    identity = compare(source)
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-workcell-static-clearance-v1.json"
    assert identity == json.loads(archive.read_text())
    assert identity["source"]["fixed_triangles"] == 498954
    assert all(r["difference_mm"] == 0 for r in identity["rows"])
    assert {round(r["source_gap_mm"], 3) for r in identity["rows"]} == {0., 4.}
    frozen = compare(drop_channel(source, next(iter(TRACKS))))
    assert any(abs(r["difference_mm"]) > 1 for r in frozen["rows"])


def test_static_clearance_receipt_binding():
    p, r = fixture()
    p["static_clearance"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="measured")
    with pytest.raises(ValueError, match="Static clearance"):
        bind(p, r, "a"*64, "web")
    p["static_clearance"].update(supplied_sha256="b"*64, status="unresolved")
    assert "local_static_clearance_unresolved" in bind(p, r, "a"*64, "web")["blockers"]
