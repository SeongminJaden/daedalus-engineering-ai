import json
from pathlib import Path

import pytest

from scripts.audit_app_stress_texture import reference
from scripts.audit_app_surface_topology import SOURCE, audit, compare, hole_control, topology
from scripts.bind_app_control_completion import planned_completion
from scripts.build_app_return_evidence import packet


def test_hole_changes_topology_while_height_probes_pass():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-surface-topology-control-v1.json"
    assert result == json.loads(path.read_text())
    assert result["sampled_height"]["paired"] == 289
    assert result["sampled_height"]["max_abs_mm"] == 0
    assert result["source_topology"]["boundary_components"] == 1
    assert result["control_topology"]["boundary_components"] == 2
    control, _, _ = hole_control(reference(SOURCE))
    screen = compare(SOURCE, control)
    assert screen["status"] == "outside_screen"
    assert set(screen["changed_invariants"]) == {"boundary_components", "euler"}


def test_stress_completion_requires_source_bound_topology():
    source = reference(SOURCE)
    p = packet("stress-base", source, 2, texture_registration=True, surface_topology=True)
    a, b = p["measurement"]["source_sha256"], p["supplied_sha256"]
    record = dict(manual_receipt_verified=True, billing_final_verified=True, control_pass_verified=True,
                  verification_reference="synthetic", input_sha256=a, packet=p,
                  receipt=dict(schema="daedalus.beta_run_receipt.v1", track="app", run_id="synthetic",
                               input_sha256=a, output_sha256=b, status="completed", build="test", preset="test",
                               receipt_reference="test", elapsed_seconds=1, quoted_credits=2, posted_debit=1))
    assert planned_completion(record) == a
    topology = p.pop("surface_topology")
    with pytest.raises(ValueError, match="passing local screen"):
        planned_completion(record)
    p["surface_topology"] = dict(topology, source_sha256="c"*64)
    with pytest.raises(ValueError, match="surface_topology source"):
        planned_completion(record)


def test_topology_invariants_survive_subdivision():
    import trimesh

    mesh = trimesh.Trimesh(vertices=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],
                           faces=[[0,1,2],[0,2,3]], process=False)
    a, b = topology(mesh), topology(mesh.subdivide())
    assert a["faces"] != b["faces"]
    for key in ("connected_components", "boundary_components", "nonmanifold_edges", "euler"):
        assert a[key] == b[key]


def test_completion_recomputes_topology_invariants():
    from copy import deepcopy
    from scripts.bind_app_control_completion import topology_contradicted

    source = reference(SOURCE)
    screen = compare(SOURCE, source)
    assert not topology_contradicted(screen)
    for field in ("vertices", "faces", "edges", "euler", "nonmanifold_edges",
                  "boundary_edges", "connected_components"):
        corrupt = deepcopy(screen)
        corrupt["supplied_topology"][field] += 1
        assert topology_contradicted(corrupt), field
    missing = dict(screen, supplied_topology={})
    assert topology_contradicted(missing)
