import json

import numpy as np

from scripts.workcell_corner_yaw import ROOT, interpolate, study


def test_short_arc_across_wrap():
    def rotate(a):
        return np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    a,b = rotate(np.pi-.1),rotate(-np.pi+.1)
    np.testing.assert_allclose(interpolate(a,b,.5),-np.eye(2),atol=1e-12)
    np.testing.assert_allclose(interpolate(a,b,1.),b,atol=1e-12)


def test_identity_has_no_bias():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert max(map(abs,report["bias_urad"].values())) < 1e-8
    assert all(not c["records"] for c in report["cases"])


def test_nominal_replay_and_source_direction():
    saved = json.loads((ROOT/"workcell-corner-yaw-v1.json").read_bytes())
    previous = json.loads((ROOT/"workcell-corner-bound-v1.json").read_bytes())
    assert saved["visual_sha256"] == previous["visual_sha256"]
    cases = saved["cases"]
    for raw,full,old in zip(cases[0]["records"],cases[-1]["records"],previous["cases"],strict=True):
        assert raw["witness_index"] == old["witness_index"] == full["witness_index"]
        np.testing.assert_allclose(raw["minimum_um"],[min(x["margins_um"]) for x in old["visual"]])
        np.testing.assert_allclose(full["minimum_um"][0],min(old["source"][0]["margins_um"]),atol=1e-7)
    assert [sum(r["minimum_um"][-1]>0 for r in c["records"]) for c in cases]==[9,9,14,14,14]
