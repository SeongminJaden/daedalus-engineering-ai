"""Prepare and screen an authored APP grating-forearm tube without running APP."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from projects.manipulator.embodiment_grating_drive_requirements import SOURCE, io as evidence
from geometry.cad_export.hollow_rect import analytic_volume
from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
from scripts.review_app_planned_receipt import review as planned_review

SUBDIVISIONS = 5
WALL_TOL_MM = .1


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def dimensions():
    record = evidence.read(evidence.choice.ROOT, SOURCE)
    beam = record["cases"][0]["candidate_props"]["beam"]
    section = beam["section"]
    if any(c["candidate_props"]["beam"] != beam for c in record["cases"]):
        raise ValueError("Inconsistent forearm evidence")
    return beam["length_m"], section["outer_width_m"], section["outer_height_m"], section["wall_thickness_m"]


def tube(length, width, height, wall):
    if not all(math.isfinite(x) and x > 0 for x in (length, width, height, wall)) or 2*wall >= min(width, height):
        raise ValueError("Invalid hollow section")
    def ring(h, w):
        return [(-h/2, -w/2), (h/2, -w/2), (h/2, w/2), (-h/2, w/2)]
    profile = ring(height, width) + ring(height-2*wall, width-2*wall)
    vertices = [(x, y, z) for x in (0., length) for y, z in profile]
    faces = []
    def quad(a, b, c, d):
        faces.extend(((a, b, c), (a, c, d)))
    for i in range(4):
        j = (i+1) % 4
        quad(i, j, j+8, i+8)
        quad(i+4, i+12, j+12, j+4)
        quad(i, i+4, j+4, j)
        quad(i+8, j+8, j+12, i+12)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("Invalid tube surface")
    return mesh


def build():
    length, width, height, wall = dimensions()
    mesh = tube(length, width, height, wall)
    for _ in range(SUBDIVISIONS):
        mesh = mesh.subdivide()
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="grating-forearm", geom_name="grating-forearm")
    return scene.export(file_type="glb", include_normals=False)


def section_bounds(mesh, x):
    """Recover closed slice components from welded line endpoints."""
    lines = trimesh.intersections.mesh_plane(mesh, [1, 0, 0], [x, 0, 0])
    points, edges = {}, set()
    for line in lines:
        keys = [tuple(np.rint(p[1:]/1e-8).astype(int)) for p in line]
        if keys[0] == keys[1]:
            continue
        for key, point in zip(keys, line):
            points[key] = point[1:]
        edges.add(tuple(sorted(keys)))
    adjacency = {key: set() for key in points}
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    if any(len(v) != 2 for v in adjacency.values()):
        return []
    spans, unseen = [], set(points)
    while unseen:
        pending, component = [unseen.pop()], []
        while pending:
            key = pending.pop()
            component.append(points[key])
            for neighbor in adjacency[key]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    pending.append(neighbor)
        spans.append([np.min(component, axis=0).tolist(), np.max(component, axis=0).tolist()])
    return sorted(spans, key=lambda v: v[1][0]-v[0][0])


def measure(blob):
    if len(blob) > 256*1024*1024:
        raise ValueError("GLB exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=True)
    nodes = list(scene.graph.nodes_geometry)
    if nodes != ["grating-forearm"]:
        raise ValueError("Expected one named forearm")
    transform, geometry = scene.graph[nodes[0]]
    mesh = scene.geometry[geometry].copy()
    mesh.apply_transform(transform)
    length, width, height, wall = dimensions()
    expected_volume = analytic_volume(length, width, height, wall)
    edges = mesh.edges_unique
    graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(mesh.vertices),)*2)
    components = connected_components(graph, directed=False, return_labels=False)
    expected_bounds = np.array([[0, -height/2, -width/2], [length, height/2, width/2]])
    bounds_error = float(np.max(np.abs(mesh.bounds-expected_bounds)))
    slices = []
    for x in (.23*length, .51*length, .79*length):
        loops = section_bounds(mesh, x)
        walls = None
        if len(loops) == 2:
            inner, outer = np.asarray(loops[0]), np.asarray(loops[1])
            walls = np.concatenate((inner[0]-outer[0], outer[1]-inner[1]))*1000
        slices.append(dict(x_m=x, yz_loop_bounds_m=loops, wall_mm=None if walls is None else walls.tolist(),
                           min_wall_mm=None if walls is None else float(walls.min())))
    volume_error = abs(float(mesh.volume)-expected_volume)/expected_volume
    wall_ok = all(s["wall_mm"] is not None and all(abs(v-wall*1000)<=WALL_TOL_MM for v in s["wall_mm"]) for s in slices)
    return dict(sha256=digest(blob), vertices=len(mesh.vertices), triangles=len(mesh.faces),
                watertight=bool(mesh.is_watertight), winding_consistent=bool(mesh.is_winding_consistent),
                volume_m3=float(mesh.volume), expected_volume_m3=expected_volume, relative_volume_error=volume_error,
                connected_components=int(components), bounds_m=mesh.bounds.tolist(), max_bounds_error_m=bounds_error, slices=slices,
                local_pass=bool(mesh.is_watertight and mesh.is_winding_consistent and components==1 and bounds_error<=1e-6
                                and volume_error<=.005 and wall_ok))


def audit():
    blob = build()
    result = measure(blob)
    if not result["local_pass"]:
        raise ValueError("Authored input failed its own geometry screen")
    return dict(schema="daedalus.app_grating_tube_preflight.v1", synthetic=True,
                design_source_sha256=SOURCE[1], dimensions_m=dimensions(), subdivisions=SUBDIVISIONS,
                input=result, app_history_verified=False, host_approved=False, quote_verified=False,
                submission_authorized=False,
                scope="Procedural tessellation of the registered forearm section. The source is a single "
                      "part, not the full robot. The 0.1 mm wall and 0.5% volume screens are illustrative. "
                      "No APP output, GPU use or manufacturing qualification is established.")


def review(bundle, receipt, cloud_bytes, supplied, plan_as_of):
    """Bind a declared APP return to a closed cloud session before measuring it."""
    result = dict(schema="daedalus.app_grating_tube_review.v1", status="review_required",
                  blockers=[], measurement=None, evidence_authenticity_verified=False, spending_authorized=False)
    try:
        source_hash = digest(build())
        if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "app"
                or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != source_hash
                or valid_sha(receipt.get("output_sha256")) != digest(supplied)
                or valid_sha(receipt.get("cloud_receipt_sha256")) != digest(cloud_bytes)):
            raise ValueError("Receipt identity mismatch")
        for key in ("run_id", "build", "preset", "receipt_reference", "cloud_session_id", "cloud_run_id"):
            if not isinstance(receipt.get(key), str) or not receipt[key].strip():
                raise ValueError("Missing receipt identity")
        valid_sha(receipt.get("settings_sha256"))
        if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
            raise ValueError("Posted debit exceeds quote")
        amount(receipt.get("elapsed_seconds"))
        cloud = json.loads(cloud_bytes)
        if cloud.get("session_id") != receipt["cloud_session_id"] or cloud.get("run_id") != receipt["cloud_run_id"]:
            raise ValueError("Cloud identity mismatch")
        checked = planned_review(bundle, receipt["cloud_session_id"], cloud, plan_as_of)
        if checked["status"] != "declared_closed":
            result["blockers"].extend(checked["blockers"] or ["cloud_closure_unverified"])
            return result
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        result["blockers"].append("invalid_or_mismatched_evidence")
        return result
    result.update(status="declared_bound", run_id=receipt["run_id"], build=receipt["build"],
                  source_sha256=source_hash, output_sha256=digest(supplied),
                  cloud_run_id=receipt["cloud_run_id"], cloud_receipt_sha256=receipt["cloud_receipt_sha256"],
                  settings_sha256=receipt["settings_sha256"], preset=receipt["preset"], measurement=measure(supplied))
    return result


def draft_issue(checked):
    """Draft at most one directional wall-loss finding from a bound review."""
    if checked.get("schema") != "daedalus.app_grating_tube_review.v1" or checked.get("status") != "declared_bound":
        return None
    m = checked["measurement"]
    if (not m["watertight"] or not m["winding_consistent"] or m["connected_components"] != 1
            or m["max_bounds_error_m"] > 1e-6 or any(s["wall_mm"] is None for s in m["slices"])):
        return None
    expected = dimensions()[3]*1000
    losses = [(s["x_m"], i, value) for s in m["slices"] for i, value in enumerate(s["wall_mm"])
              if value < expected-WALL_TOL_MM]
    if not losses:
        return None
    x, side, measured = min(losses, key=lambda v: v[2])
    return dict(schema="daedalus.app_grating_tube_issue_draft.v1", mechanism="wall_thickness_loss",
                run_id=checked["run_id"], build=checked["build"], preset=checked["preset"],
                source_sha256=checked["source_sha256"], output_sha256=checked["output_sha256"],
                cloud_run_id=checked["cloud_run_id"], cloud_receipt_sha256=checked["cloud_receipt_sha256"],
                settings_sha256=checked["settings_sha256"], slice_x_m=x, wall_index=side,
                expected_wall_mm=expected, measured_wall_mm=measured, tolerance_mm=WALL_TOL_MM,
                consequence="The returned wall is thinner than the analytic forearm used for structural screening.",
                reproduction="Compare the returned GLB wall at the recorded section with the source section; "
                             "retain the same build and preset. Confirm with a controlled repeat before attribution.",
                evidence_authenticity_verified=False, submitted=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="Write one new local synthetic GLB")
    p.add_argument("--measure", type=Path, help="Measure a supplied local GLB")
    p.add_argument("--review", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURNED"))
    p.add_argument("--plan-as-of")
    p.add_argument("--draft-issue", action="store_true", help="Draft wall loss from the bound review only")
    args = p.parse_args()
    if sum(bool(x) for x in (args.output, args.measure, args.review)) > 1 or bool(args.review) != bool(args.plan_as_of):
        p.error("Choose one mode. Review requires --plan-as-of")
    if args.draft_issue and not args.review:
        p.error("--draft-issue requires --review")
    if args.review:
        bundle, receipt, cloud, returned = args.review
        if returned.stat().st_size > 256*1024*1024:
            p.error("Return exceeds local size limit")
        result = review(json.loads(bundle.read_bytes()), json.loads(receipt.read_bytes()), cloud.read_bytes(),
                        returned.read_bytes(), args.plan_as_of)
        if args.draft_issue:
            result = draft_issue(result)
    elif args.measure:
        if args.measure.stat().st_size > 256*1024*1024:
            p.error("GLB exceeds local size limit")
        result = measure(args.measure.read_bytes())
    else:
        result = audit()
        if args.output:
            with args.output.open("xb") as f:
                f.write(build())
            if digest(args.output.read_bytes()) != result["input"]["sha256"]:
                raise ValueError("Export identity mismatch")
    print(json.dumps(result, indent=2, allow_nan=False))
