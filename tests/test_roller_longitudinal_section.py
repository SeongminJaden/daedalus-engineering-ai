"""A local roller-pin break between the three transverse inspection stations."""
from pathlib import Path

import pytest
import trimesh

from core.section_clearance import measure as section
from scripts.measure_workcell_pin_profiles import measure as profiles


def test_split_pin_passes_station_checks_but_leaves_a_longitudinal_gap(tmp_path):
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-roller-405-source.glb"
    source = trimesh.load_scene(path, process=False)
    control = trimesh.Scene()
    for mesh in source.dump():
        if mesh.metadata["name"] != "pin-12-0":
            control.add_geometry(mesh)
            continue
        low, high = mesh.bounds[:, 2]
        for start, end in [(low, .0016), (.002, high)]:
            piece = mesh.copy()
            piece.vertices[:, 2] = start + (mesh.vertices[:, 2] - low) * (end - start) / (high - low)
            control.add_geometry(piece)
    out = tmp_path / "split.glb"
    control.export(out)
    result = profiles(out, [5.75, 6.25], roller_index=12)
    assert result["passing_all_stations"] == {"+Z": [12], "-Z": [12]}
    window = dict(plane="y", at=.781, project="z", window=[.001, .004, .593, .607])
    assert section(source, **window)["widths_m"] == pytest.approx([.003])
    cut = section(trimesh.load_scene(out, process=False), **window)
    assert cut["gaps_m"] == pytest.approx([.0004], abs=1e-8)
    assert cut["widths_m"] == pytest.approx([.0006, .002], abs=1e-8)
