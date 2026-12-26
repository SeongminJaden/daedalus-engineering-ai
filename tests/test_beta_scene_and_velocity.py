import json
from pathlib import Path

import numpy as np
import pytest
import trimesh

from scripts import audit_web_bank_scene_containment as scene
from scripts import plan_web_bushing_bank as bank
from scripts import screen_app_stereo_velocity_error as velocity

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_scene_containment_resolves_overlap_and_preserves_open_uncertainty():
    box = trimesh.creation.box(extents=[2, 2, 2])
    small = trimesh.creation.box(extents=[.1, .1, .1])
    far = small.copy().apply_translation([5, 0, 0])
    rows, _, _ = scene.classify_pairs({"pin": small.triangles},
                                      {"box": box.triangles, "far": far.triangles,
                                       "open": box.triangles[:-1]})
    assert {r["static"]: r["status"] for r in rows} == {
        "box": "contained", "far": "aabb_disjoint", "open": "unresolved"}
    assert not scene.overlaps(np.array([[0, 0, 0], [1, 1, 1]]),
                              np.array([[2, 2, 2], [3, 3, 3]]))


def test_scene_containment_reproduces():
    report = scene.audit()
    assert report == json.loads((ROOT / "web-bank-scene-containment-v1.json").read_text())
    assert len(report["pairs"]) == 2*report["static_nodes"]
    assert report["counts"]["aabb_disjoint"] == 290


def test_scene_export_gate_binds_exact_candidate():
    report = json.loads((ROOT / "web-bank-scene-containment-v1.json").read_text())
    checks = bank.scene_checks(report["candidate_sha256"], report["source_sha256"])
    assert checks["checked_pairs"] == 290
    with pytest.raises(ValueError):
        bank.scene_checks("wrong", report["source_sha256"])


def test_velocity_screen_reproduces_and_preserves_oracle():
    report = velocity.audit()
    assert report == json.loads((ROOT / "app-stereo-velocity-error-v1.json").read_text())
    rows = [r for r in report["rows"] if r["relative_velocity_error"] == 0]
    assert len(rows) == 4 and all(r["passes"] for r in rows)
    assert all(r["result"]["estimated_velocity"]["center_mm"] < 1e-7 for r in rows)
    assert any(not r["passes"] for r in report["rows"] if abs(r["relative_velocity_error"]) >= .5)
