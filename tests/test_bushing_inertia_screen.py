import json
import numpy as np
import pytest

from scripts.bushing_inertia_screen import ROOT, bushings, screen


def reference():
    return bushings(ROOT/"isolated-bushing-415-source.glb")["bushing-3-0"]


def test_shift_invariance_and_open_base():
    part = reference()
    original = screen(part)
    assert original["solid"] and abs(original["shift_delta_cm3"]) < 1e-9
    part.apply_translation([.5, 1., -.25])
    assert screen(part)["solid"] == pytest.approx(original["solid"])
    part.update_faces(part.face_normals[:, 1] > -.99)
    damaged = screen(part)
    assert damaged["solid"] is None and damaged["boundary_edges"] > 0
    assert abs(damaged["shift_delta_cm3"]) > 1


def test_no_volume_inference_from_zero_translation_delta():
    part = reference()
    part.update_faces(np.abs(part.face_normals[:, 1]) > .1)
    result = screen(part)
    assert abs(result["shift_delta_cm3"]) < 1e-9 and result["solid"] is None


def test_archived_sources_and_export_coverage():
    data = json.loads((ROOT/"bushing-inertia-400-415-v1.json").read_bytes())
    rows = data["workcell"]["parts"]
    assert len(rows) == 36 and set(rows) == set(data["source"]["parts"])
    assert all(r["solid"] is None and r["boundary_edges"] > 0 for r in rows.values())
    assert all(r["solid"] for r in data["source"]["parts"].values())
    assert data["isolated"]["parts"]["bushing-3-0"]["solid"]
