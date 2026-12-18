import json

import pytest
from scripts.workcell_instances import ROOT, ROSTER, load, study, verify
from scripts.bushing_inertia_screen import inspect
from scripts.workcell_label_transfer import sample, summarize


@pytest.fixture(scope="module")
def control():
    return study()


def test_shared_geometry_preserves_all_placements(control, tmp_path):
    blob, data = control
    assert data == json.loads((ROOT/"workcell-instances-001.json").read_bytes())
    assert data["unique_meshes"] == 112 and data["mesh_nodes"] == 147
    assert len(blob) < data["source_bytes"]/2
    assert all(r["instanced_gap_um"] > 0 and r["source_gap_um"] > 0 for r in data["rows"])
    path = tmp_path/"control.glb"
    path.write_bytes(blob)
    report = inspect(path, ROSTER)
    assert len(report["parts"]) == 36 and all(row["solid"] for row in report["parts"].values())


def test_first_hit_labels_use_node_identity(control):
    source = load((ROOT/"complex-workcell-001.glb").read_bytes())
    candidate = load(control[0])
    groups = summarize(sample(source), sample(candidate))
    assert sum(row["both"] for row in groups.values()) == 1080


def test_wrong_instance_pose_is_rejected(control):
    source = load((ROOT/"complex-workcell-001.glb").read_bytes())
    candidate = load(control[0])
    candidate.graph.update(frame_to="bushing-0-1", translation=[0, 0, 0], geometry="bushing-0-0")
    with pytest.raises(ValueError, match="placement"):
        verify(source, candidate)
