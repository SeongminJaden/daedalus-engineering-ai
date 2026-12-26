"""Screen bounded multi-bushing compression on the synthetic workcell."""
import argparse
import io
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import audit_web_bushing_bore as bore
from scripts import choose_web_bushing_resolution as choose
from scripts import pack_web_bushing_candidate as pack
from scripts.audit_workcell_topology import topology
from scripts.prepare_animated_slide import encode, parse

COUNTS = (1, 4, 12)
GRID = .001
NAMES = tuple(f"bushing-{row}-{col}" for row in (3, 2, 1, 0) for col in range(8, -1, -1))


def build(source, count):
    if count not in COUNTS:
        raise ValueError("Unregistered bank size")
    names = NAMES[:count]
    if names[0] != bore.NODE:
        raise ValueError("Unexpected packing anchor")
    blob = source
    for name in names:
        blob = choose.clustered(blob, GRID, name)
    original, _ = parse(source)
    doc, binary = parse(blob)
    # Redirect orphaned original position accessors to the corresponding
    # clustered position data before removing unused buffer views.
    for name in names[1:]:
        node, = [n for n in original["nodes"] if n.get("name") == name]
        mesh = node["mesh"]
        old = original["meshes"][mesh]["primitives"][0]["attributes"]["POSITION"]
        new = doc["meshes"][mesh]["primitives"][0]["attributes"]["POSITION"]
        refs = [p for m in doc["meshes"] for p in m["primitives"]
                if old in p["attributes"].values() or old == p.get("indices")]
        if refs or any(old in (s["input"], s["output"]) for a in doc.get("animations", []) for s in a["samplers"]):
            raise ValueError("Original position accessor is shared")
        doc["accessors"][old] = doc["accessors"][new].copy()
    return pack.compact(encode(doc, binary), source)


def scene_meshes(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    out = {}
    for name in NAMES:
        if name not in scene.graph.nodes_geometry:
            raise ValueError(f"Missing {name}")
        transform, geom = scene.graph[name]
        out[name] = scene.geometry[geom].copy().apply_transform(transform)
    return out


def audit():
    source, manifest = choose.export.candidate()
    original = scene_meshes(source)
    reference = {}
    for name, mesh in original.items():
        center = mesh.bounds.mean(axis=0)
        reference[name] = (center, bore.sample(mesh, center), topology(mesh))
    rows = []
    for count in COUNTS:
        blob = build(source, count)
        meshes = scene_meshes(blob)
        checks = []
        for name in NAMES:
            center, radii, top = reference[name]
            got = bore.sample(meshes[name], center)
            other = topology(meshes[name])
            complete = all(x is not None and y is not None for x, y in zip(radii, got, strict=True))
            error = max(abs(x-y) for x, y in zip(radii, got, strict=True)) if complete else None
            clearance = min(got)-bore.GAUGE_RADIUS_MM if complete else None
            same = all(top[k] == other[k] for k in ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles"))
            checks.append(dict(node=name, triangles=other["triangles"], topology_preserved=same,
                               max_radial_error_mm=error, min_clearance_mm=clearance,
                               passes=same and complete and error <= bore.RADIAL_TOLERANCE_MM and clearance >= 0))
        rows.append(dict(count=count, bytes=len(blob), sha256=choose.export.spacing.digest(blob),
                         selected_nodes=list(NAMES[:count]), all_bores_pass=all(r["passes"] for r in checks),
                         checks=checks))
    eligible = [r for r in rows if r["all_bores_pass"]]
    best = min(eligible, key=lambda r: r["bytes"]) if eligible else None
    return dict(schema="daedalus.web_bushing_bank.v1", source_sha256=manifest["glb_sha256"],
                source_bytes=len(source), grid_m=GRID, options=rows,
                selected_count=best["count"] if best else None,
                scope="Local bounded bank clustering with sampled bore and topology checks on all 36 bushings. "
                      "Camera performance for the bank, animated clearance and WEB execution remain unassessed.")


def local_checks(candidate_sha256, source_sha256):
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    reports = {}
    for label, filename in (("camera", "web-bushing-bank-camera-v1.json"),
                            ("sweep", "web-bushing-bank-sweep-v1.json"),
                            ("motion_topology", "web-bank-motion-topology-v1.json")):
        raw = (root / filename).read_bytes()
        report = json.loads(raw)
        if (report["candidate_sha256"] != candidate_sha256
                or report["source_sha256"] != source_sha256):
            raise ValueError(f"{label} report identity mismatch")
        reports[label] = (report, hashlib.sha256(raw).hexdigest())
    motion, motion_sha = reports["motion_topology"]
    pair = motion["pin_pair"]
    if (not motion["connectivity_pass"] or pair.get("status") != "bounded"
            or pair.get("supplied_sha256") != candidate_sha256 or pair["minimum_lower_bound_mm"] <= 0):
        raise ValueError("Local connectivity or moving-pair screen failed")
    camera, camera_sha = reports["camera"]
    sweep, sweep_sha = reports["sweep"]
    expected = {(name, view) for name in NAMES[:12] for view in ("axial", "oblique", "reverse")}
    rows = camera["rows"]
    if len(rows) != len(expected) or {(r["node"], r["view"]) for r in rows} != expected:
        raise ValueError("Incomplete camera roster")
    lost = sum(n for r in rows for k, n in r["transitions"].items()
               if k.startswith("visible_to_") and k != "visible_to_visible")
    depths = [r["max_paired_visible_depth_error_mm"] for r in rows
              if r["max_paired_visible_depth_error_mm"] is not None]
    fine = sweep["refinements"][-1]
    if lost or not depths or max(depths) > .5 or fine["subdivisions"] != 8 or fine["minimum_lower_bound_mm"] <= 0:
        raise ValueError("Local camera or sweep screen failed")
    return dict(camera_report_sha256=camera_sha, sweep_report_sha256=sweep_sha,
                motion_topology_report_sha256=motion_sha, pin_pair_lower_bound_mm=pair["minimum_lower_bound_mm"],
                lost_visible_rays=lost, max_visible_depth_error_mm=max(depths),
                minimum_swept_lower_bound_mm=fine["minimum_lower_bound_mm"])


def scene_checks(candidate_sha256, source_sha256):
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-bank-scene-containment-v1.json"
    raw = path.read_bytes()
    report = json.loads(raw)
    if (report["candidate_sha256"] != candidate_sha256 or report["source_sha256"] != source_sha256
            or report["pin_pair_initial"] not in ("clear", "aabb_disjoint")):
        raise ValueError("Scene containment identity or pin-pair check failed")
    rows = report["pairs"]
    keys = {(r["pin"], r["static"]) for r in rows}
    pins = {p for p, _ in keys}
    nodes = {n for _, n in keys}
    if (pins != {"pin-00-0", "pin-01-0"} or len(nodes) != report["static_nodes"]
            or len(rows) != len(pins)*len(nodes) or len(keys) != len(rows)
            or any(r["status"] not in ("clear", "aabb_disjoint") for r in rows)):
        raise ValueError("Incomplete or unresolved scene containment")
    return dict(scene_containment_report_sha256=hashlib.sha256(raw).hexdigest(), checked_pairs=len(rows))


def dynamic_camera_checks(candidate_sha256, source_sha256):
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-bank-dynamic-camera-v1.json"
    raw = path.read_bytes()
    report = json.loads(raw)
    if report["candidate_sha256"] != candidate_sha256 or report["source_sha256"] != source_sha256:
        raise ValueError("Dynamic camera report identity mismatch")
    expected = {(name, view, t) for name in NAMES[:12] for view in ("axial", "oblique", "reverse")
                for t in (0., .125, .25, .375, .5, .625, .75, .875, 1.)}
    rows = report["rows"]
    if len(rows) != len(expected) or {(r["node"], r["view"], r["time_s"]) for r in rows} != expected:
        raise ValueError("Incomplete dynamic camera roster")
    lost = sum(n for r in rows for k, n in r["transitions"].items()
               if k.startswith("visible_to_") and k != "visible_to_visible")
    depths = [r["max_paired_visible_depth_error_mm"] for r in rows
              if r["max_paired_visible_depth_error_mm"] is not None]
    if lost or not depths or not np.isfinite(depths).all() or max(depths) > .5:
        raise ValueError("Dynamic camera screen failed")
    return dict(dynamic_camera_report_sha256=hashlib.sha256(raw).hexdigest(),
                dynamic_lost_visible_rays=lost, dynamic_max_depth_error_mm=max(depths))


def export_selected(directory):
    decision = audit()
    count = decision["selected_count"]
    if count is None:
        raise ValueError("No eligible bank")
    row, = [r for r in decision["options"] if r["count"] == count]
    source, _ = choose.export.candidate()
    blob = build(source, count)
    if choose.export.spacing.digest(blob) != row["sha256"]:
        raise ValueError("Selected bank changed")
    checks = local_checks(row["sha256"], decision["source_sha256"])
    checks.update(scene_checks(row["sha256"], decision["source_sha256"]))
    checks.update(dynamic_camera_checks(row["sha256"], decision["source_sha256"]))
    directory = Path(directory)
    glb, manifest = directory / "bushing-bank.glb", directory / "bank-manifest.json"
    if glb.exists() or manifest.exists():
        raise FileExistsError("Output already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(blob)
    record = dict(source_sha256=decision["source_sha256"], selected_count=count,
                  selected_sha256=row["sha256"], selected_nodes=row["selected_nodes"],
                  local_checks=checks, service_result=None, credit_quote=None)
    with manifest.open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_selected(args.output_dir) if args.output_dir else audit(), indent=2, allow_nan=False))
