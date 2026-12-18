import json

import numpy as np
import pytest

from scripts.workcell_translation_path import ROOT, intervals, study


def test_tangent_contact_splits_open_interval():
    result = intervals(np.array([2.]), np.array([[3.,4.]]), np.array([1.,0.]), 1, 1.)
    a,b = result["open_intervals_um"]
    assert result["start_clear"] and result["end_clear"]
    assert a[1] == b[0] == pytest.approx(2/np.sqrt(5))


def test_identical_source_and_first_loss():
    run = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for c in run["cases"]:
        assert c["source"] == c["visual"]
        assert all(r["start_clear"] and not r["end_clear"] for r in c["source"])
        assert 15 < min(r["open_intervals_um"][0][1] for r in c["source"]) < 16


def test_replay_all_discrete_translation_classifications():
    d = json.loads((ROOT/"workcell-translation-path-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-paired-yaw-v1.json").read_bytes())
    for k in ("reference_index","visual_sha256","source_sha256","collision_sha256","diameter_mm"):
        assert d[k] == prior[k]
    for trial in prior["cases"]:
        c, = (x for x in d["cases"] if x["sign"]*trial["angle_urad"]>0)
        distance = trial["limit_um"]
        def passing(rows):
            return {i for i,r in enumerate(rows) if (r["end_clear"] if distance==20 else
                    any(lo < distance < hi for lo,hi in r["open_intervals_um"]))}
        a,b = passing(c["source"]),passing(c["visual"])
        expected = trial["comparisons"]["translation"]
        assert (len(a),len(b)) == (expected["source_clear"],expected["visual_clear"])
        assert sorted(a-b) == expected["lost"]
        assert sorted(b-a) == expected["gained"]
