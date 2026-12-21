import json
from itertools import product

import numpy as np

from scripts.workcell_probe_mount import ROOT, PARENT, archive, envelope, inspect


def test_extreme_flange_rims_inside_bounds():
    error = np.array([.5, .05, 1.])
    phi = np.linspace(0, 2*np.pi, 33)
    for length in (15, 19, 20, 150):
        low, high = envelope(length, 40, error)
        for t, azimuth in product((length, length+20), phi):
            a = np.radians(2.5)
            radial = np.array([np.cos(azimuth), 0, np.sin(azimuth)])
            y = np.array([0, 1, 0])
            axis = radial*np.sin(a)+y*np.cos(a)
            u = radial*np.cos(a)-y*np.sin(a)
            v = np.cross(axis, u)
            rim = t*axis+25*(np.outer(np.cos(phi), u)+np.outer(np.sin(phi), v))
            assert np.all(rim+[25,783.25,40]-error >= low-1e-10)
            assert np.all(rim+[1125,783.6,40]+error <= high+1e-10)


def test_rail_witness_and_standoff_controls():
    d = json.loads((ROOT/"workcell-web-400-probe-mount.json").read_bytes())
    stem = archive("workcell-web-400-probe-stem.json", PARENT)
    ball = archive("workcell-web-400-spherical-tip.json", stem["parent_sha256"])
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    inputs = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    assert inspect(ROOT/"complex-workcell-001.glb", inputs["sha256"]["source"],
                   ball["xyz_error_mm"]) == d["cases"]["source"]
    for result in d["cases"].values():
        x,y,z = result["lane7_rail_point_mm"]
        assert x == 575 and 798.6 < y < 818.6
        assert all(abs(z-lane) < 25 for lane in (40, 49))
        assert [r["length_mm"] for r in result["rows"]] == [15,19,20,150]
        for row in result["rows"]:
            assert len(row["lanes"]) == 8
            assert row["lanes"][7]["feature"] == "rail-0"
            gap = min(v["lower_mm"] for v in row["lanes"])
            assert (gap >= 2) == (row["length_mm"] >= 20)
