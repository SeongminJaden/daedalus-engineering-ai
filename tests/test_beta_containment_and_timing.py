import json
from pathlib import Path

import numpy as np
import pytest
import trimesh

from scripts import audit_web_bank_containment as solid
from scripts import screen_app_stereo_time_skew as timing

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_containment_distinguishes_hole_from_material_and_open_mesh():
    ring = trimesh.creation.annulus(r_min=1, r_max=2, height=1, sections=48)
    small = trimesh.creation.box(extents=[.1, .1, .1])
    in_hole = solid.solid(small.triangles)
    assert solid.containment(in_hole, solid.solid(ring.triangles)) == "clear"
    small.apply_translation([1.5, 0, 0])
    assert solid.containment(solid.solid(small.triangles), solid.solid(ring.triangles)) == "contained"
    assert solid.containment(solid.solid(ring.triangles), solid.solid(small.triangles)) == "contained"
    assert solid.solid(small.triangles[:-1]) is None
    assert solid.containment(None, in_hole) == "unresolved"


def test_bank_containment_reproduces():
    result = solid.audit()
    assert result == json.loads((ROOT / "web-bank-containment-v1.json").read_text())
    assert result["clear"] == 72
    assert result["contained"] == result["unresolved"] == 0


def test_timing_skew_and_velocity_oracle_reproduce():
    result = timing.audit()
    assert result == json.loads((ROOT / "app-stereo-time-skew-v1.json").read_text())
    rows = {(r["direction"], r["skew_s"]): r for r in result["rows"]}
    assert rows["lateral", 0.]["passes"]
    assert rows["lateral", .005]["passes"]
    assert not rows["lateral", .01]["passes"]
    assert all(r["result"]["known_velocity_oracle"]["center_mm"] < 1e-7 for r in rows.values())
    with pytest.raises(ValueError):
        timing.evaluate(timing.visibility.gripper.reference(), [], [np.nan, 0, 0], 0.)
