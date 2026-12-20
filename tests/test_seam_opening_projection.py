import json

import numpy as np
import pytest

from scripts.seam_opening_projection import ROOT, opening_peak, study
from scripts.workcell_seam_diagnostics import study as export


def test_tapered_opening_clips_finite_endpoints_and_excludes_edges():
    edges = np.array([[[0.,0.],[2.,0.]], [[0.,0.],[2.,2.]]])
    rays = np.array([[[1.,.5],[1.,1.5],[1.,0.],[3.,.5]]])
    assert opening_peak(edges,rays) == .25
    assert opening_peak(edges[:,::-1],rays) == .25
    assert opening_peak([edges[0],edges[0]],rays) == 0
    with pytest.raises(ValueError, match="correspondence"):
        opening_peak([edges[0],edges[1,::-1]],rays)


def test_replay_of_valid_depth_measurements(tmp_path):
    path = tmp_path / "controls"
    export(path)
    report = study(path)
    assert report == json.loads((ROOT/"workcell-seam-opening-projection-v1.json").read_bytes())
    for group, count, excluded, misses in zip(report["cases"],[120,72],[0,24],[28,12],strict=True):
        rows = group["results"]
        assert len(rows) == count+excluded
        assert sum(r["agrees"] is None for r in rows) == excluded
        valid = [r for r in rows if r["observed"] is not None]
        assert all(r["predicted"] == r["observed"] for r in valid)
        assert sum(r["predicted"] < report["threshold"] for r in valid) == misses
