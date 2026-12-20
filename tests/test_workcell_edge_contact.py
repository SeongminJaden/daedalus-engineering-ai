import json

import numpy as np
import pytest

from scripts.workcell_edge_contact import ROOT, TARGETS, study


def test_identity_and_prior_thresholds():
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    report = json.loads((ROOT/"workcell-edge-contact-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-edge-dropout-v1.json").read_bytes())
    assert report["visual_sha256"]==prior["visual_sha256"]
    for a,b,old in zip(live["cases"][:2],live["cases"][2:],report["cases"][:2],strict=True):
        assert a==dict(b,scene="source")==old
    for row in report["cases"]:
        ref, = (c for c in prior["cases"] if (c["scene"],c["available"])==(row["scene"],row["available"]))
        assert (row["target"],row["tray"])==(ref["target"],ref["limiting_tray"])
        assert row["rows"][1]["chord_limit_um"]==ref["contact_limit_um"]


def test_shared_offsets_cross_only_the_limiting_target():
    report = json.loads((ROOT/"workcell-edge-contact-v1.json").read_bytes())
    for case in report["cases"]:
        offsets = np.array(case["endpoint_offsets_um"])
        np.testing.assert_allclose(offsets.sum(axis=0),0.,atol=1e-9)
        np.testing.assert_allclose(np.linalg.norm(offsets,axis=1),5.,atol=1e-8)
        before,hit,after = case["rows"]
        for r in case["rows"]:
            assert np.linalg.norm(r["translation_um"])==pytest.approx(r["chord_limit_um"],abs=1e-7)
        assert min(before["margins_um"])>0
        assert abs(hit["facet_gap_um"])<1e-7
        assert abs(min(hit["margins_um"]))<1e-7
        assert [t for t,g in zip(TARGETS,after["margins_um"],strict=True) if g<=0]==[case["target"]]
