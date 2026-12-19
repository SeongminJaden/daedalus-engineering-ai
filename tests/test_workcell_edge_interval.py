import json

import numpy as np
import pytest

from scripts.workcell_edge_interval import ROOT, bound, study


def test_boundary_tie_and_antipodes():
    edge = dict(length_um=100., edge_turn_urad=0., signed_errors_urad=[0.,2e5])
    assert bound([edge,edge],4.)["choice"] == 0
    assert bound([edge,edge],50*np.sin(.1))["choice"] is None
    assert bound([edge,dict(edge,edge_turn_urad=np.pi*1e6)],0)["reason"] == "possible_antipodes"
    assert bound([dict(edge,signed_errors_urad=[0.,0.]),edge],0)["ambiguous"]
    with pytest.raises(ValueError):
        bound([edge,edge],50)


def test_wrapped_mean():
    a = dict(length_um=100.,edge_turn_urad=(np.pi-.01)*1e6,signed_errors_urad=[1e4,-4e5])
    result = bound([a,dict(a,edge_turn_urad=(-np.pi+.01)*1e6)],1)
    lo,hi = result["interval_urad"]
    assert lo < np.pi*1e6 < hi
    assert result["choice"] == 0


def test_bound_contains_sampled_endpoint_errors():
    original = json.loads((ROOT/"workcell-edge-pair-v1.json").read_bytes())
    rng = np.random.default_rng(137)
    for edges in original["observations"].values():
        for radius in (1.,2.,20.,25.):
            result = bound(edges,radius)
            angles = rng.uniform(-np.pi,np.pi,(1000,2,2))
            errors = np.diff(radius*np.exp(1j*angles),axis=2)[:,:,0]
            turns = np.array([e["edge_turn_urad"] for e in edges])*1e-6
            observed = turns + np.angle(errors+[e["length_um"] for e in edges])
            means = np.angle(np.exp(1j*observed).sum(axis=1))
            lo,hi = result["interval_urad"]
            assert np.all((lo<=means*1e6)&(means*1e6<=hi))
            if not result["ambiguous"]:
                diagonals = turns[0]+np.array(edges[0]["signed_errors_urad"])*1e-6
                assert np.all(np.abs(means[:,None]-diagonals).argmin(axis=1)==result["choice"])


def test_coverage_keeps_ambiguous_targets_unassessed():
    report = json.loads((ROOT/"workcell-edge-interval-v1.json").read_bytes())
    assert [r["assessed"] for r in report["cases"]] == [20,20,15,15,15,15,0,0]
    for record in (report,study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)):
        for r in record["cases"]:
            assert r["assessed"] == 5*sum(v["choice"] is not None for v in r["trays"].values())
            assert (r["assessed"]==0) == (r["minimum_um"] is None)


def test_marker_uncertainty_can_cross_a_bisector_or_merge_directions():
    edge = dict(length_um=1000.,edge_turn_urad=0.,signed_errors_urad=[0.,2e5],diagonal_um=[100.,100.])
    assert bound([edge,edge],0,4.)["choice"] == 0
    assert bound([edge,edge],0,50*np.sin(.1))["ambiguous"]
    near = dict(edge,signed_errors_urad=[1e6,1.01e6])
    assert bound([near,near],0,.3)["ambiguous"]
    with pytest.raises(ValueError):
        bound([edge,edge],0,50.)


def test_joint_coverage_and_source_ties():
    report = json.loads((ROOT/"workcell-edge-interval-v1.json").read_bytes())
    assert [r["assessed"] for r in report["joint_cases"]] == [20,20,20,15,15,10,0,0,0,0]
    source = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert all(r["assessed"] == 0 for r in source["joint_cases"][1:])
