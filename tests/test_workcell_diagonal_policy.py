import json

import numpy as np
import pytest

from scripts.workcell_diagonal_policy import ROOT, envelope, study


def test_arc_interior_and_ends():
    normals = np.array([[1.,0.], [0.,1.], [-1.,0.], [0.,-1.]])
    np.testing.assert_allclose(envelope(np.array([10.,0.]), normals, 18.), [0.,10.,16.2,10.])
    with pytest.raises(ValueError):
        envelope(np.array([10.,0.]), normals, 21.)


def test_identity_and_monotonicity():
    r = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for c in r["cases"]:
        assert c["source"] == c["visual"]
    for a,b in zip(r["cases"],r["cases"][1:]):
        for ta,tb in zip(a["source"],b["source"],strict=True):
            assert max(o["minimum_um"] for o in ta["options"]) >= max(o["minimum_um"] for o in tb["options"])


def test_continuous_classification_matches_interval_archive():
    r = json.loads((ROOT/"workcell-diagonal-policy-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-translation-path-v1.json").read_bytes())
    for k in ("collision_sha256","source_sha256","visual_sha256","reference_index"):
        assert r[k] == old[k]
    for c in r["cases"]:
        for label in ("source","visual"):
            for i,tray in enumerate(c[label]):
                for j,option in enumerate(tray["options"]):
                    indices = range(i*10+j,i*10+10,2)
                    for index, gap in zip(indices,option["target_margins_um"],strict=True):
                        def passes(path):
                            return path["start_clear"] and path["open_intervals_um"][0][1] >= c["limit_um"] and (
                                c["limit_um"] < 20 or path["end_clear"])
                        assert (gap>0) == all(passes(row[label][index]) for row in old["cases"])
                    assert (j in tray["selected"]) == (option["minimum_um"] == max(x["minimum_um"] for x in tray["options"]))


def test_source_choice_retains_initial_failures_on_export():
    cases = json.loads((ROOT/"workcell-diagonal-policy-v1.json").read_bytes())["cases"]
    assert [c["visual_clear_with_source_choice"] for c in cases] == [12,10,6,4,0]
    assert [c["visual_clear"] for c in cases] == [20,20,16,12,0]
    assert [c["source_clear"] for c in cases] == [20,20,20,20,0]
