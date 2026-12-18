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
