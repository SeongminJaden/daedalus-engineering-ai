import json
from pathlib import Path

import numpy as np

from scripts import workcell_probe_omission as scan


def test_bridge_replaces_exactly_two_edges():
    assert scan.omitted_bounds([1,2,3,4], [9,8,0]) == [3,1,0]
    assert scan.omitted_bounds([4,3,2,1], [9,8,7]) == [1,1,3]


def test_omissions_against_dense_interpolation():
    archive = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-omission.json"
    x = np.linspace(500,650,30001)
    for case,p in zip(json.loads(archive.read_text())["cases"],(scan.QUINTIC,scan.SEPTIC),strict=True):
        length = case["ramp_mm"]
        truth = scan.profile(x,length,p)
        assert [r["omitted_tick"] for r in case["omissions"]] == list(range(1,len(scan.NODES)-1))
        for r in case["omissions"]:
            nodes = np.delete(scan.NODES,r["omitted_tick"])
            peak = abs(np.interp(x,nodes,scan.profile(nodes,length,p))-truth).max()
            assert abs(peak-r["peak_mm"]) < 1e-7
            assert peak < case["any_phase_error_mm"]
            assert r["lower_mm"]["export"] > 0 > case["any_phase_lower_mm"]["export"]


def test_box_crossing_unresolved():
    triangle = np.array([[[0.,0.,0.],[0.,1.,0.],[0.,0.,1.]]])
    points = np.array([[-30.,0.,0.],[0.,30.,0.],[30.,0.,0.]])
    assert scan.bounds(triangle,np.zeros(3),points)[0] <= 0
