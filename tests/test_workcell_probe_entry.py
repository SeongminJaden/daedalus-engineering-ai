import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_entry import PARENT, RADIUS, archive, classify


def test_vertex_intersection_enclosure():
    tri = np.array([[[0.,13.,0.],[0.,14.,1.],[0.,14.,-1.]]])
    runs = classify(tri,[-10,0,0],[10,0,0])["runs"]
    assert [r["status"] for r in runs] == ["clear","unresolved","contact","unresolved","clear"]
    root = np.sqrt(RADIUS**2-13**2)
    for r,x in zip(runs[1::2],(-root,root)):
        assert r["start_mm"] <= x <= r["end_mm"]


def test_distinct_endpoint_faces_do_not_certify_middle():
    tri = np.array([[[x,13.,0.],[x,14.,1.],[x,14.,-1.]] for x in (-10,10)])
    runs = classify(tri,[-10,0,0],[10,0,0])["runs"]
    assert [r["status"] for r in runs] == ["contact","unresolved","clear","unresolved","contact"]
    assert classify(tri,[-10,0,0],[10,0,0],0)["runs"][0]["status"]=="unresolved"


def test_partition_and_station_reference():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-entry.json").read_text())
    assert data["parent_sha256"] == PARENT
    prior = archive("workcell-web-400-probe-continuous.json",PARENT)
    lanes = archive("workcell-web-400-probe-lanes.json",prior["parent_sha256"])
    for key,result in data["cases"].items():
        runs = result["runs"]
        assert runs[0]["start_mm"]==25 and runs[-1]["end_mm"]==1125
        assert all(a["end_mm"]==b["start_mm"] for a,b in zip(runs,runs[1:]))
        assert all(r["end_mm"]-r["start_mm"]<.001 for r in runs if r["status"]=="unresolved")
        hits = [[int(np.ceil(r["start_mm"])),int(np.floor(r["end_mm"]))] for r in runs if r["status"]=="contact"]
        assert hits==lanes["cases"][key][2]["runs_x_mm"]
