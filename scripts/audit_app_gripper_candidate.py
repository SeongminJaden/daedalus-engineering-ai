"""Compare one local APP return with the refined synthetic gripper input."""
import argparse
import io
import json
from pathlib import Path

import trimesh

from scripts import app_gripper_aperture as aperture
from scripts import choose_app_gripper_opening as opening
from scripts import export_app_gripper_refinement as export
from scripts import screen_app_gripper_workpiece as workpiece
from scripts.audit_app_gripper_function import compare as function
from scripts.audit_app_surface_topology import topology


def mesh_summary(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy().apply_transform(transform)
        rows[name] = topology(mesh)
    if not rows:
        raise ValueError("Empty gripper")
    return rows


def audit(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size budget")
    reference, manifest = export.candidate()
    functional = function(blob, reference)
    a, b = mesh_summary(reference), mesh_summary(blob)
    invariants = ("connected_components", "boundary_components", "nonmanifold_edges", "euler")
    changed = {name: [k for k in invariants if a[name][k] != b[name][k]]
               for name in sorted(a.keys() & b.keys())}
    changed = {name: fields for name, fields in changed.items() if fields}
    section = workpiece.screen(blob)
    return dict(schema="daedalus.app_gripper_candidate_audit.v1",
                reference_sha256=manifest["glb_sha256"], supplied_sha256=aperture.digest(blob),
                functional=functional["screens"], missing_nodes=sorted(a.keys()-b.keys()),
                added_nodes=sorted(b.keys()-a.keys()), changed_invariants=changed,
                reference_faces=sum(r["faces"] for r in a.values()),
                supplied_faces=sum(r["faces"] for r in b.values()),
                minimum_sampled_clearance_mm=(min(r["worst_width_clearance_mm"] for r in section["sections"])
                    if all(r["worst_width_clearance_mm"] is not None for r in section["sections"]) else None),
                scope="Local file comparison to the refined input. Topology invariants and sampled "
                      "functional geometry do not establish contact force, GPU execution or APP provenance.")


def controls():
    reference, _ = export.candidate()
    missing = opening.opened(aperture.fixture(omit_left_tooth=2), .5)
    return dict(schema="daedalus.app_gripper_candidate_controls.v1",
                identity=audit(reference), coarse_control=audit(opening.opened(aperture.fixture(), .5)),
                missing_tooth_function=function(missing, reference)["screens"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
