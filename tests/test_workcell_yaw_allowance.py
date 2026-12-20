import json

import numpy as np
import pytest

from scripts.workcell_yaw_allowance import ROOT, sizing, study


def test_distinguishes_uncertain_and_infeasible_directions():
    assert sizing(1e-5,1.1e-5,10.5)["status"]=="unresolved_bracket"
    assert sizing(1e-5,1.1e-5,12)["status"]=="direction_exhausts_allowance"
    finite = sizing(1e-5,1.1e-5,2.)
    assert np.arcsin(.01/finite["sufficient_mm"])+2e-6 == pytest.approx(1e-5)
    assert np.arcsin(finite["endpoint_radius_at_550mm_um"]/275000)==pytest.approx(8e-6)
    with pytest.raises(ValueError):
        sizing(.1,.2,-1)


def test_archive_identity_and_rounded_length_replay():
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    saved = json.loads((ROOT/"workcell-yaw-allowance-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-yaw-baseline-v1.json").read_bytes())
    assert saved["visual_sha256"]==prior["visual_sha256"]
    for a,b,c in zip(live["results"][:2],live["results"][2:],saved["results"][:2],strict=True):
        assert a==dict(b,scene="source")==c
    for row,old in zip(saved["results"],prior["results"],strict=True):
        assert row["cases"][0]["trials"][0]["sufficient_mm"]==old["cases"][1]["sufficient_baseline_mm"]
        assert row["cases"][-1]["status"]=="insufficient_initial_clearance"
        for case in row["cases"][:-1]:
            lengths = []
            for t in case["trials"]:
                if t["status"]=="finite":
                    assert t["verified_minimum_um"]>case["allowance_um"]
                    assert (t["sufficient_mm"]<=550)==(t["minimum_at_550mm_um"]>case["allowance_um"])
                    lengths.append(t["sufficient_mm"])
            assert np.all(np.diff(lengths)>0)
