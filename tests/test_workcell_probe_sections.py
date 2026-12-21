import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_sections import phases, section, probe, PARENT


def test_disk_chord_and_vertex():
    y = 783.6-np.sqrt(probe.RADIUS**2-1)
    tri = np.array([[[0,y,83],[0,y,87],[1,y,85]]])
    np.testing.assert_allclose(section(tri,0),[[-1,1]],atol=1e-10)
    assert section(tri,1) == [[0,0]]
    assert not section(tri,2)
    tri[:,:,1] -= 1
    assert not section(tri,0)


def test_common_phase_requires_simultaneous_detection():
    windows = {1:[[-1.9,-1.8]],2:[[.4,.5]]}
    assert phases(windows,4)["fraction"] == 0
    assert phases(windows,40)["fraction"] == pytest.approx(1)


def test_limiting_station_and_all_sampled_grids():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-sections.json").read_text())
    assert data["parent_sha256"] == PARENT
    grid = probe.archive("workcell-web-400-probe-phase.json",PARENT)
    assert not data["cases"]["source"]["contact_z_offsets_mm"]
    case = data["cases"]["export"]
    contacts = case["contact_z_offsets_mm"]
    assert list(map(int,contacts)) == list(range(569,583))
    widths = {x:b-a for x,[(a,b)] in contacts.items()}
    assert min(widths,key=widths.get) == "569"
    assert 4/88 < widths["569"] < 4/87
    assert all(phases(contacts,n)["fraction"] < 1 for n in range(1,88))
    assert phases(contacts,88)["fraction"] == 1
    for row in case["coverage"]:
        assert row == phases(contacts,row["rays"])
    for trial in grid["cases"]["export"]:
        bands = phases(contacts,trial["rays_per_row"])["all_hit_phase_mm"]
        for i,misses in enumerate(trial["missed_x_mm_by_phase"]):
            assert any(a<=i/32<=b for a,b in bands) == (not misses)
