import json

import numpy as np
import pytest

from scripts.workcell_edge_recovery import ROOT, mean_yaw, study


def test_only_restored_edge_contributes_uncertainty():
    center,half = mean_yaw(np.pi-.1,-np.pi+.1,100.,5.)
    assert center==pytest.approx(np.pi)
    assert half==pytest.approx(np.arcsin(.1)/2)
    with pytest.raises(ValueError):
        mean_yaw(0.,np.pi-.01,100.,5.)
    with pytest.raises(ValueError):
        mean_yaw(0.,0.,10.,5.)


def test_identity_and_fixed_perturbations():
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    saved = json.loads((ROOT/"workcell-edge-recovery-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-edge-contact-v1.json").read_bytes())
    assert prior["visual_sha256"]==saved["visual_sha256"]
    for a,b,c in zip(live["results"][:2],live["results"][2:],saved["results"][:2],strict=True):
        assert a==dict(b,scene="source")==c
    for result,original in zip(saved["results"],prior["cases"],strict=True):
        assert result["original"]==original["available"]
        assert result["endpoint_offsets_um"]==original["endpoint_offsets_um"]
        nominal,bounded = result["cases"]
        for a,b,c in zip(nominal["rows"],bounded["rows"],original["rows"],strict=True):
            assert a["chord_limit_um"]==b["chord_limit_um"]==c["chord_limit_um"]
            assert min(b["margins_um"])>1.3
            assert np.all(np.array(a["margins_um"])>=np.array(b["margins_um"])-1e-9)
