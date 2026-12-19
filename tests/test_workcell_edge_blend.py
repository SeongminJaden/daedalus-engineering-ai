import json

import numpy as np
import pytest

from scripts.workcell_edge_blend import ROOT, edge_reference, study


def test_wrap_and_possible_antipodes():
    def edge(angle):
        return dict(length_um=100.,edge_turn_urad=angle*1e6)
    rot,half = edge_reference([edge(np.pi-.02),edge(-np.pi+.02)],1.)
    np.testing.assert_allclose(rot,-np.eye(2),atol=1e-12)
    assert half == pytest.approx(np.arcsin(.02))
    with pytest.raises(ValueError):
        edge_reference([edge(0),edge(np.pi-.03)],1.)


def test_control_has_no_eligible_targets():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert all(not row["records"] for row in result["cases"])


def test_corner_only_and_equal_weight_minima():
    report = json.loads((ROOT/"workcell-edge-blend-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-corner-yaw-v1.json").read_bytes())
    assert report["visual_sha256"] == old["visual_sha256"]
    assert report["cases"][0]["records"] == old["cases"][0]["records"]
    assert len(report["cases"][2]["records"])==14
    assert min(r["minimum_um"][-1] for r in report["cases"][2]["records"])==pytest.approx(2.5458,abs=.0001)
    for case in report["cases"]:
        for record in case["records"]:
            assert np.all(np.diff(record["minimum_um"]) <= 0.)
