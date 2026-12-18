from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_interlocked_chain import build, inspect


def test_source_and_open_shell_control(tmp_path):
    source = Path(__file__).resolve().parents[1]/"docs/physical_ai/interlocked-chain-001.glb"
    assert source.read_bytes()==build()
    result = inspect(source)
    assert result["faces"]==73728 and len(result["shells"])==12
    for i, part in enumerate(result["shells"]):
        assert part["closed"] and part["oriented"] and part["euler"]==0
        np.testing.assert_allclose(part["center_mm"],[25.6*i,0,0],atol=.0001)
    mesh = trimesh.load_scene(source,process=False).to_mesh()
    mesh.update_faces(np.arange(1,len(mesh.faces)))
    damaged = tmp_path/"open.glb"
    mesh.export(damaged)
    assert sum(not s["closed"] for s in inspect(damaged)["shells"])==1


def test_linked_tubes_and_negative_controls():
    import pytest
    from scripts.prepare_interlocked_chain import shells
    from scripts.check_chain_links import verify, tube

    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/interlocked-chain-001.glb"
    parts = shells(path)
    proof = verify(parts)
    assert proof["pairs"]==66 and proof["linked_neighbors"]==11
    assert .389 < proof["minimum_gap_bound_mm"] < .4
    detached = parts[0].copy().apply_translation([.040,0,0])
    with pytest.raises(ValueError,match="winding"):
        tube(detached,0,25.6)
    for i,m in enumerate(parts):
        m.apply_translation([.0006*i,0,0])
    with pytest.raises(ValueError,match="separation"):
        verify(parts,26.2)


def test_refinement_preserves_source_and_archived_inventory():
    import json
    from scripts.prepare_interlocked_chain import shells
    from scripts.check_chain_links import verify

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    source = data/"interlocked-chain-001.glb"
    report = json.loads((data/"chain-web-613.json").read_text())
    assert report["source_sha256"]==inspect(source)["sha256"]
    assert len(report["shells"])==12
    assert all(s["closed"] and s["oriented"] and s["euler"]==0 for s in report["shells"])
    assert sum(s["faces"] for s in report["shells"])==34730
    assert verify(shells(source),refine=True)["minimum_gap_bound_mm"]>.389
    assert report["refined"]["minimum_gap_bound_mm"]>.26


def test_clearance_skew_edges_and_vertex_face():
    from scripts.measure_chain_clearance import closest_features
    a = np.array([[[-2.,0,0],[2,0,0],[0,0,-2]]])
    b = np.array([[[0.,-2,1],[0,2,1],[0,0,3]]])
    result = closest_features(a,b)
    np.testing.assert_allclose(result["witness_mm"],[[0,0,0],[0,0,1]])
    c = np.array([[[-2.,-2,0],[2,-2,0],[0,2,0]]])
    d = np.array([[[0.,0,.4],[1,0,2],[0,1,2]]])
    np.testing.assert_allclose(closest_features(d,c)["gap_mm"],.4)


def test_chain_distance_witnesses():
    import json
    from scripts.measure_chain_clearance import measure
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    saved = json.loads((data/"chain-web-613-clearance.json").read_text())
    source = measure(data/"interlocked-chain-001.glb",saved["source"]["sha256"])
    assert len(source["rows"])==11
    np.testing.assert_allclose(source["minimum_mm"],.399751204,atol=1e-8)
    for before,after in zip(source["rows"],saved["export"]["rows"],strict=True):
        assert before["pair"]==after["pair"]
        assert .388 < after["gap_mm"] < before["gap_mm"]
        x,y = np.array(after["witness_mm"])
        np.testing.assert_allclose(np.linalg.norm(x-y),after["gap_mm"])


def test_swept_contact_crosses_between_endpoints():
    from scripts.measure_chain_pull import swept_contact

    a = np.array([[[0.,0,0],[0,1,0],[0,0,1]]])
    b = a+[.4,0.,0.]
    np.testing.assert_allclose(swept_contact(a,b,np.array([1.,0,0]))["travel_mm"],.4)
    assert swept_contact(a,b,np.array([.39,0,0])) is None
    assert swept_contact(a,b,np.array([-1.,0,0])) is None


def test_axial_pull_source_and_short_stroke():
    import json
    from scripts.measure_chain_pull import measure, swept_contact
    from scripts.prepare_interlocked_chain import shells

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    path = data/"interlocked-chain-001.glb"
    ref = json.loads((data/"chain-web-613-clearance.json").read_text())
    saved = json.loads((data/"chain-web-613-pull.json").read_text())
    source = measure(path,ref["source"])
    parts = shells(path)
    for row,out in zip(source["rows"],saved["export"]["rows"],strict=True):
        assert row["moving"]==out["moving"]
        assert row["travel_mm"]>.395>out["travel_mm"]>=out["static_gap_mm"]
        i,j = row["moving"],row["fixed"]
        assert swept_contact(parts[i].triangles*1000,parts[j].triangles*1000,
                             np.array(row["stroke_mm"])*.79) is None


def test_chain_take_up_and_consistency_with_end_pulls():
    import json
    from scripts.measure_chain_pull import measure

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    ref = json.loads((data/"chain-web-613-clearance.json").read_text())
    pulls = json.loads((data/"chain-web-613-pull.json").read_text())
    saved = json.loads((data/"chain-web-613-takeup.json").read_text())
    source = measure(data/"interlocked-chain-001.glb",ref["source"],cumulative=True)
    np.testing.assert_allclose(source["offsets_mm"],saved["source"]["offsets_mm"],atol=1e-7)
    for key,report in saved.items():
        travel = np.diff(report["offsets_mm"])
        assert len(travel)==11 and np.all(travel>0)
        np.testing.assert_allclose(travel,[r["travel_mm"] for r in report["rows"]])
        np.testing.assert_allclose(travel[[0,-1]],[r["travel_mm"] for r in pulls[key]["rows"]])
        np.testing.assert_allclose(travel.sum(),report["total_mm"])
    assert 0.080 < source["total_mm"]-saved["export"]["total_mm"] < 0.081


def test_twist_changes_only_odd_links_and_preserves_axial_position():
    import json
    import pytest
    from scripts.measure_chain_twist import twisted
    from scripts.prepare_interlocked_chain import shells

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    parts = shells(data/"interlocked-chain-001.glb")
    moved = twisted(parts,30)
    with pytest.raises(ValueError):
        twisted(parts,31)
    for i,(a,b) in enumerate(zip(parts,moved,strict=True)):
        np.testing.assert_allclose(a.vertices[:,0],b.vertices[:,0])
        assert np.array_equal(a.vertices,b.vertices)==(i%2==0)
    study = json.loads((data/"chain-web-613-twist.json").read_text())
    base = json.loads((data/"chain-web-613-takeup.json").read_text())
    for key,report in study.items():
        assert report["sha256"]==base[key]["sha256"]
        assert [row["degrees"] for row in report["rows"]]==[-30,-15,0,15,30]
        np.testing.assert_allclose(report["rows"][2]["offsets_mm"],base[key]["offsets_mm"])
        for row in report["rows"]:
            assert min(np.diff(row["offsets_mm"]))>report["initial_lower_bound_mm"]
            assert row["offsets_mm"][-1]==row["total_mm"]
