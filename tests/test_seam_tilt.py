import json

import numpy as np
import pytest

from scripts.seam_tilt import ROOT, fixture, plane_peak, study


def test_ray_interpolation_and_footprint():
    mesh, edges, _ = fixture([2,2],.88,slope=.12)
    plate = mesh.vertices[-8:].copy()
    rays = np.array([[[.5e-6,0],[1.5e-6,0],[.5e-6,.0058]]])
    assert plane_peak(edges,rays,plate,1e-6) == 2/3
    plate[0,2] = 0
    with pytest.raises(ValueError):
        plane_peak(edges,rays,plate,1e-6)


def test_tilt_recovers_missed_detections():
    report = study()
    assert report == json.loads((ROOT/"workcell-seam-tilt-v1.json").read_bytes())
    counts = []
    hashes = set()
    for case in report["cases"]:
        hashes.add(case["reference_sha256"])
        observed = []
        for row in case["results"]:
            hashes.add(row["sha256"])
            assert row["observed"] == row["tilted"]
            assert max(row["flat"]) == 0
            observed.extend(row["observed"])
        assert len(observed) == 48
        counts.append(sum(v >= report["threshold"] for v in observed))
    assert counts == [0,7,12,0]
    assert len(hashes) == 20
