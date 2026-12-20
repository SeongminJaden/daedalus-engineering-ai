import json

import numpy as np
import pytest

from scripts.workcell_yaw_baseline import ROOT, required_mm, residual, study


def test_tangent_endpoint_errors_and_common_rotation():
    for bias in (0.,.0001,-.002,np.pi-1e-6,-np.pi+1e-6):
        for sign in (-1,1):
            assert residual(500,5,bias,sign)==pytest.approx(sign*np.arcsin(10/500000),abs=1e-12)
    with pytest.raises(ValueError):
        residual(.01,5,0,1)
    with pytest.raises(ValueError):
        required_mm(5,0)


def test_source_and_contact_bounds():
    control = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    saved = json.loads((ROOT/"workcell-yaw-baseline-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-shared-yaw-v1.json").read_bytes())
    assert saved["visual_sha256"]==prior["visual_sha256"]
    for a,b,c in zip(control["results"][:2],control["results"][2:],saved["results"][:2],strict=True):
        assert a==dict(b,scene="source")==c
    for result,old in zip(saved["results"],prior["results"],strict=True):
        for case,ref in zip(result["cases"],old["cases"],strict=True):
            assert case["clear_urad"]==ref["clear_bound_urad"]
            span = case["sufficient_baseline_mm"]
            assert np.arcsin(.01/span)*1e6==pytest.approx(case["clear_urad"])
            for t in case["tests"]:
                assert (t["baseline_mm"]>span)==t["guaranteed_clear"]==(t["endpoint_replay_um"]>0)
