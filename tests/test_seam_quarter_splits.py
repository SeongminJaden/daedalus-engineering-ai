import json

import numpy as np
import pytest
import trimesh

from scripts.seam_negative_control import subdivide
from scripts.seam_quarter_splits import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_subdivision_locations_and_invalid_endpoints():
    mesh = trimesh.Trimesh([[0,0,0],[0,0,4],[2,0,2]], [[0,1,2]], process=False)
    for f in (.25, .75):
        split = subdivide(mesh, fraction=f)
        np.testing.assert_equal(split.vertices[-1], [0,0,4*f])
        np.testing.assert_allclose(split.area_faces/mesh.area, [f,1-f])
    for f in (0,1,float("nan")):
        with pytest.raises(ValueError, match="interior"):
            subdivide(mesh, fraction=f)


def test_quarter_split_replay_keeps_extra_flags(tmp_path):
    path = tmp_path / "bundle"
    export(path)
    report = study(path)
    assert report == json.loads((ROOT/"workcell-seam-quarter-splits-v1.json").read_bytes())
    assert [c["fraction"] for c in report["cases"]] == [.25,.75]
    assert len({f for c in report["cases"] for f in c["files"].values()}) == 12
    for c in report["cases"]:
        assert c["counts"] == dict(invalid_depth=8,hit=0,extra=2,miss=0,clear=38)
        for r in c["results"]:
            if r["valid"]:
                assert r["peak"] <= r["coverage_bound"]
            if r["screen_result"] == "extra":
                assert r["peak"] < .25 <= r["coverage_bound"]
