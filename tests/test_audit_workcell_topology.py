import json
from pathlib import Path

import trimesh

from scripts.audit_workcell_topology import compare, topology
from scripts.prepare_complex_workcell_motion import SOURCE


def test_welding_and_missing_face():
    box = trimesh.creation.box()
    # Disconnect face indices, keeping coincident vertex positions as in GLB seams.
    split = trimesh.Trimesh(vertices=box.triangles.reshape(-1, 3),
                            faces=list(zip(range(0, 36, 3), range(1, 36, 3), range(2, 36, 3))),
                            process=False)
    closed = topology(split)
    assert closed["components"] == 1 and closed["boundary_edges"] == 0
    split.update_faces(list(range(11)))
    opened = topology(split)
    assert opened["components"] == 1 and opened["boundary_edges"] == 3


def test_disconnected_parts_and_degenerate_face():
    a, b = trimesh.creation.box(), trimesh.creation.box()
    b.apply_translation([3, 0, 0])
    merged = trimesh.util.concatenate([a, b])
    assert topology(merged)["components"] == 2
    merged.faces = list(merged.faces) + [[0, 0, 1]]
    assert topology(merged)["degenerate_triangles"] == 1


def test_pinned_source_identity():
    report = compare(SOURCE.read_bytes())
    assert report["source_nodes"] == report["candidate_nodes"] == 147
    assert not report["changed_nodes"] and not report["missing_nodes"]
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-workcell-topology-source-v1.json"
    assert report == json.loads(archive.read_text())
