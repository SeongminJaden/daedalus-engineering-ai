import json

import numpy as np

from scripts.workcell_pin_footprint import ROOT, aggregate, offsets, study


def test_depth_reducers_and_incomplete_pixel():
    values = aggregate(np.array([[1., 1., 4.], [2., -np.inf, 5.]]))
    assert {k:v[0] for k,v in values.items()} == {"mean":2., "median":1., "nearest":4.}
    assert all(np.isnan(v[1]) for v in values.values())
    for side in (5, 7):
        centers = offsets(side).reshape(4, 4, side**2, 2)[:, :, side**2//2]
        np.testing.assert_allclose(np.linalg.norm(centers,axis=-1), .00998)


def test_footprint_controls_and_job_archive():
    record = json.loads((ROOT / "workcell-pin-footprint-400.json").read_bytes())
    control = study((ROOT / "complex-workcell-001.glb").read_bytes())
    assert control["shared"] == record["shared"]
    assert all(r["counts"] == {"clear":36} for r in control["candidate"]["rows"])
    assert [len(r["false_alarms"]) for r in control["shared"]["rows"] if r["method"]=="mean"
            and r["width_um"]==100] == [28, 0]
    rows = record["candidate"]["rows"]
    assert all(not r["missing"] for r in rows)
    assert [len(r["missed"]) for r in rows if r["method"]=="nearest"] == [0,6,17,31,0,10,17,31]
    assert all(r["failed"] == 114 for r in rows if r["method"]=="median")
