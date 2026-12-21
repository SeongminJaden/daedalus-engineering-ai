import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_section_grid as model


def test_grid_archive_and_independent_section_mass():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-section-grid-v1.json"
    archive=json.loads(path.read_text())
    assert model.study()==archive
    assert len(archive["sites"])==8 and len(archive["candidates"])==180
    for r in archive["candidates"]:
        w,h,t=np.asarray(r["dimensions_mm"])/1000
        mass=2700*archive["length_m"]*(w*h-(w-2*t)*(h-2*t))
        np.testing.assert_allclose(mass,r["metrics"]["forearm_mass_kg"],rtol=1e-12,atol=0)
        assert set(r["failed"])=={k for k in model.CAPS if r["metrics"][k]>model.CAPS[k]}
    for e in archive["envelopes"].values():
        rows=[r for r in archive["candidates"] if r["dimensions_mm"][0]<=e["outer_width_limit_mm"] and r["dimensions_mm"][1]<=e["outer_height_limit_mm"] and not r["failed"]]
        assert e["passing"]==len(rows)
        assert e["minimum_mass_kg"]==min((r["metrics"]["forearm_mass_kg"] for r in rows),default=None)
