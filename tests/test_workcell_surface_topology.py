import json
from pathlib import Path

import numpy as np
import pytest
import trimesh

from scripts import review_workcell_surface_topology as review
from scripts import study_workcell_topology_control as study


def test_closed_surface_and_missing_face():
    mesh = trimesh.creation.box()
    triangles = mesh.vertices[mesh.faces]
    closed = review.invariants(triangles)
    opened = review.invariants(triangles[1:])
    assert (closed["components"], closed["euler"], closed["boundary_edges"]) == (1, 2, 0)
    assert (opened["components"], opened["euler"], opened["boundary_edges"]) == (1, 1, 3)
    assert opened["boundary_length_m"] > 0
    with pytest.raises(ValueError):
        review.invariants(np.full((1, 3, 3), np.nan))


def test_registered_workcell_control():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-topology-control-v1.json").read_text())
    assert actual == recorded
    clean, cut = (actual["controls"][k] for k in ("subdivided", "missing_face"))
    assert clean["changed_nodes"] == []
    assert cut["changed_nodes"] == [actual["node"]]
    assert clean["node"]["candidate"]["euler"] == 0
    assert cut["node"]["candidate"]["euler"] == -1
    assert cut["node"]["candidate"]["boundary_edges"] == 3
    assert cut["app_input_limits"]["triangle_instances"] == clean["app_input_limits"]["triangle_instances"]-1
