"""Compare a local GLB to the synthetic label-roll source at its fixed bore axis."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_topology import topology
from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
from scripts.check_complex_workcell_bore_resolution import bore_radius
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_label_roll import CENTER, build, sha
from scripts.review_app_planned_receipt import review as planned_app_review
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.screen_workcell_label_roll_camera import SOURCE_SHA, VIEWS

MAX_BYTES = 256 * 1024 * 1024
NAMES = ("label-roll-spool", "label-roll-arbor", "label-roll-jaw-left", "label-roll-jaw-right")


def mesh_at(scene, name):
    if name not in scene.graph.nodes_geometry:
        return None
    transform, geometry = scene.graph[name]
    return scene.geometry[geometry].copy().apply_transform(transform)


def measure(scene):
    meshes = {n: mesh_at(scene, n) for n in NAMES}
    missing = [n for n, m in meshes.items() if m is None]
    topology_rows = {n: topology(m) for n, m in meshes.items() if m is not None}
    if any(meshes[n] is None for n in NAMES[:2]):
        return dict(status="unresolved", missing=missing, topology=topology_rows, margin_um=None)
    center = CENTER + [0, .865, 0]
    spool = trimesh.intersections.mesh_plane(meshes[NAMES[0]], [0, 1, 0], center)
    shaft = trimesh.intersections.mesh_plane(meshes[NAMES[1]], [0, 1, 0], center)
    try:
        radius = bore_radius(spool, center[[0, 2]])
        if not len(shaft):
            raise ValueError("Missing arbor section")
        arbor = np.linalg.norm(shaft[:, :, [0, 2]] - center[[0, 2]], axis=2).max()
    except (ValueError, IndexError):
        return dict(status="unresolved", missing=missing, topology=topology_rows, margin_um=None)
    return dict(status="measured", missing=missing, topology=topology_rows,
                bore_radius_mm=float(radius * 1000), arbor_radius_bound_mm=float(arbor * 1000),
                margin_um=float((radius - arbor) * 1e6))


def camera_samples(scene):
    target = mesh_at(scene, NAMES[0])
    if target is None:
        return {name: [None] * 16 for name in VIEWS}
    angles = np.arange(16) * (2 * np.pi / 16)
    points = CENTER + np.column_stack((.0105 * np.cos(angles), np.full(16, .885), .0105 * np.sin(angles)))
    rows = {}
    for view, eye in VIEWS.items():
        eye = np.asarray(eye)
        low, high = np.minimum(eye, points.min(axis=0)), np.maximum(eye, points.max(axis=0))
        other, names, ends = [], [], []
        for name in sorted(scene.graph.nodes_geometry):
            if name == NAMES[0]:
                continue
            transform, geometry = scene.graph[name]
            mesh = scene.geometry[geometry]
            corners = trimesh.transform_points(trimesh.bounds.corners(mesh.bounds), transform)
            if np.any(corners.max(axis=0) < low) or np.any(corners.min(axis=0) > high):
                continue
            triangles = mesh.copy().apply_transform(transform).triangles
            other.append(triangles)
            names.append(name)
            ends.append(len(triangles) + (ends[-1] if ends else 0))
        obstacles = np.concatenate(other) if other else None
        samples = []
        for point in points:
            direction = point - eye
            direction /= np.linalg.norm(direction)
            hit = first_hit(target.triangles, eye, direction)
            if not np.isfinite(hit):
                samples.append(None)
                continue
            block, index = first_hit(obstacles, eye, direction, with_index=True) if other else (np.inf, None)
            blocked = block < hit - 1e-6
            blocker = names[int(np.searchsorted(ends, index, side="right"))] if blocked else None
            samples.append(dict(visible=not blocked, target_hit_m=hit, blocker=blocker))
        rows[view] = samples
    return rows


def camera_compare(source, candidate):
    a, b = camera_samples(source), camera_samples(candidate)
    views = {}
    for view in VIEWS:
        pairs = []
        for x, y in zip(a[view], b[view], strict=True):
            if x is None or y is None:
                pairs.append(dict(status="unresolved"))
            else:
                pairs.append(dict(status="sampled", source_visible=x["visible"], candidate_visible=y["visible"],
                                  candidate_blocker=y["blocker"], depth_delta_mm=(y["target_hit_m"]-x["target_hit_m"])*1000))
        views[view] = dict(lost_visible=sum(p.get("source_visible", False) and not p.get("candidate_visible", False)
                                         for p in pairs if p["status"] == "sampled"),
                           gained_visible=sum(p.get("candidate_visible", False) and not p.get("source_visible", False)
                                           for p in pairs if p["status"] == "sampled"),
                           unresolved=sum(p["status"] == "unresolved" for p in pairs), samples=pairs)
    return dict(views=views, scope="Fixed source lip rays and double-sided triangles. No rendered detection.")


def compare(candidate, camera=False, axial=False):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    def load(blob):
        return trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    source_scene, candidate_scene = load(source), load(candidate)
    a, b = measure(source_scene), measure(candidate_scene)
    if a["status"] != "measured" or a["missing"]:
        raise ValueError("Invalid reference")
    delta = b["margin_um"] - a["margin_um"] if b["status"] == "measured" else None
    lost = (a["margin_um"] > 0 and b["margin_um"] <= 0) if delta is not None else None
    result = dict(schema="daedalus.workcell_label_roll_return.v1", source_sha256=SOURCE_SHA,
                candidate_sha256=sha(candidate), source=a, candidate=b, margin_delta_um=delta,
                lost_positive_bound=lost, service_provenance_verified=False,
                scope="Named-node connectivity and one fixed-axis mid-plane radial bound. "
                      "A nonpositive bound does not prove interference. No full insertion or contact is assessed.")
    if camera:
        result["camera"] = camera_compare(source_scene, candidate_scene)
    if axial:
        from scripts.screen_workcell_label_roll_axial import screen
        full_a, full_b = (screen(mesh_at(scene, NAMES[0]), mesh_at(scene, NAMES[1]))
                          for scene in (source_scene, candidate_scene))
        valid = full_a["status"] == full_b["status"] == "bounded"
        result["axial"] = dict(source=full_a, candidate=full_b,
                               margin_delta_um=(full_b["radial_surface_margin_um"] -
                                                full_a["radial_surface_margin_um"]) if valid else None,
                               lost_positive_bound=(full_a["radial_surface_margin_um"] > 0 and
                                                    full_b["radial_surface_margin_um"] <= 0) if valid else None)
    return result


def bind_receipt(receipt, candidate, track, expected_input=SOURCE_SHA):
    if (track not in ("web", "app") or len(candidate) > MAX_BYTES
            or receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != track
            or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != valid_sha(expected_input)
            or valid_sha(receipt.get("output_sha256")) != sha(candidate)):
        raise ValueError("Incomplete or mismatched receipt")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing " + key)
    valid_sha(receipt.get("settings_sha256"))
    if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
        raise ValueError("Reconcile debit before review")
    amount(receipt.get("elapsed_seconds"))


def review_web(receipt, candidate, camera=False, axial=False):
    bind_receipt(receipt, candidate, "web")
    return dict(track="web", run_id=receipt["run_id"], build=receipt["build"],
                settings_sha256=receipt["settings_sha256"], review=compare(candidate, camera, axial))


def bind_app_cloud(receipt, bundle, cloud_bytes, plan_as_of):
    if receipt.get("cloud_receipt_sha256") != sha(cloud_bytes):
        raise ValueError("Cloud receipt hash mismatch")
    cloud = json.loads(cloud_bytes)
    session = receipt.get("cloud_session_id")
    if (not isinstance(session, str) or not session.strip() or cloud.get("session_id") != session
            or not receipt.get("cloud_run_id") or receipt["cloud_run_id"] != cloud.get("run_id")):
        raise ValueError("Cloud session or run mismatch")
    return planned_app_review(bundle, session, cloud, plan_as_of)


def review_app(receipt, candidate, bundle, cloud_bytes, plan_as_of, camera=False, axial=False):
    bind_receipt(receipt, candidate, "app")
    plan = bind_app_cloud(receipt, bundle, cloud_bytes, plan_as_of)
    if plan["status"] != "declared_closed" or plan["blockers"]:
        return dict(track="app", status="review_required", blockers=plan["blockers"], review=None,
                    evidence_authenticity_verified=False, spending_authorized=False)
    return dict(track="app", status="declared_bound", run_id=receipt["run_id"], build=receipt["build"],
                settings_sha256=receipt["settings_sha256"], cloud_receipt_sha256=sha(cloud_bytes),
                review=compare(candidate, camera, axial), evidence_authenticity_verified=False, spending_authorized=False)


def control(kind):
    source = build()
    if kind == "ridge":
        from scripts.screen_workcell_label_roll_axial import ridge_control
        return ridge_control(source)
    if kind == "identity":
        return source
    doc, data = parse(source)
    if kind == "no_arbor":
        node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == NAMES[1]]
        doc["scenes"][doc.get("scene", 0)]["nodes"].remove(node)
        return encode(doc, data)
    node, = [n for n in doc["nodes"] if n.get("name") == NAMES[0]]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale")):
        raise ValueError("Expected identity spool")
    if kind == "shifted":
        node["translation"] = [30e-6, 0, 0]
    elif kind == "missing":
        node["name"] = "unidentified-spool-control"
    else:
        raise ValueError("Unknown control")
    return encode(doc, data)


def controls():
    rows = {}
    for kind in ("identity", "shifted", "missing", "no_arbor"):
        result = compare(control(kind), camera=True)
        rows[kind] = dict(candidate_sha256=result["candidate_sha256"],
                          status=result["candidate"]["status"], margin_um=result["candidate"]["margin_um"],
                          lost_positive_bound=result["lost_positive_bound"],
                          missing=result["candidate"]["missing"],
                          camera={name: {k: view[k] for k in ("lost_visible", "gained_visible", "unresolved")}
                                  for name, view in result["camera"]["views"].items()})
    return dict(schema="daedalus.workcell_label_roll_controls.v1", source_sha256=SOURCE_SHA,
                synthetic=True, cases=rows, service_provenance_verified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--control", choices=("identity", "shifted", "missing", "no_arbor", "ridge"))
    group.add_argument("--controls", action="store_true")
    group.add_argument("--candidate", type=Path)
    p.add_argument("--web-receipt", type=Path)
    p.add_argument("--app-receipt", type=Path)
    p.add_argument("--app-bundle", type=Path)
    p.add_argument("--cloud-receipt", type=Path)
    p.add_argument("--plan-as-of")
    p.add_argument("--camera", action="store_true")
    p.add_argument("--axial", action="store_true")
    args = p.parse_args()
    if args.web_receipt and not args.candidate:
        p.error("A WEB receipt requires a candidate")
    app_fields = (args.app_receipt, args.app_bundle, args.cloud_receipt, args.plan_as_of)
    if any(app_fields) and (not all(app_fields) or not args.candidate or args.web_receipt):
        p.error("APP requires a candidate, receipt, bundle and cloud receipt with plan timestamp")
    if args.controls:
        print(json.dumps(controls(), indent=2, allow_nan=False))
        raise SystemExit(0)
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    blob = control(args.control) if args.control else args.candidate.read_bytes()
    if args.app_receipt:
        result = review_app(json.loads(args.app_receipt.read_bytes()), blob, json.loads(args.app_bundle.read_bytes()),
                            args.cloud_receipt.read_bytes(), args.plan_as_of, args.camera, args.axial)
    elif args.web_receipt:
        result = review_web(json.loads(args.web_receipt.read_bytes()), blob, args.camera, args.axial)
    else:
        result = compare(blob, args.camera, args.axial)
    print(json.dumps(result, indent=2, allow_nan=False))
