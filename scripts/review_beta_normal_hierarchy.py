"""Review declared returns for the explicit-normal hierarchy fixtures."""
import argparse
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts import prepare_beta_normal_hierarchy as fixture
from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
from scripts.prepare_animated_slide import encode, parse

MAX_BYTES = 256 * 1024 * 1024
SAMPLES = 64
MAX_FACES = 100_000
MAX_DISTANCE_MM = .1
MANIFEST = Path(__file__).resolve().parents[1] / "docs/physical_ai/beta-normal-hierarchy-inputs-v1.json"


def source_fixture(track):
    source, manifest = fixture.build(track)
    pinned = json.loads(MANIFEST.read_text())["tracks"][track]
    identity_fields = ("track", "source_sha256", "glb_sha256", "bytes", "target",
                       "vertices", "triangles", "normal_sha256")
    if any(manifest[k] != pinned[k] for k in identity_fields):
        raise ValueError("Generated source differs from pinned manifest")
    return source, manifest


def attribute(doc, data, index, kind, components):
    a = doc["accessors"][index]
    view = doc["bufferViews"][a["bufferView"]]
    types = {5123: np.dtype("<u2"), 5125: np.dtype("<u4"), 5126: np.dtype("<f4")}
    if (a["type"] != kind or a["componentType"] not in types or "sparse" in a or
            a.get("normalized", False) or view["buffer"] != 0):
        raise ValueError("Unsupported accessor")
    dtype = types[a["componentType"]]
    size = components*dtype.itemsize
    stride = view.get("byteStride", size)
    offset = a.get("byteOffset", 0)
    count = a["count"]
    if (type(count) is not int or not 0 < count <= 1_000_000 or stride < size or offset < 0
            or offset+(count-1)*stride+size > view["byteLength"]):
        raise ValueError("Invalid accessor range")
    start = view.get("byteOffset", 0)+offset
    if start < 0 or start+(count-1)*stride+size > len(data):
        raise ValueError("Accessor exceeds binary buffer")
    return np.ndarray((count, components), dtype=dtype, buffer=data, offset=start,
                      strides=(stride, dtype.itemsize)).copy()


def unit(v):
    length = np.linalg.norm(v, axis=-1)
    if not np.isfinite(length).all() or np.any(length < 1e-12):
        raise ValueError("Undefined normal")
    return v/length[..., None]


def target_mesh(blob, name):
    if len(blob) > MAX_BYTES:
        raise ValueError("GLB exceeds local size limit")
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == name and "mesh" in n]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if primitive.get("mode", 4) != 4 or primitive.get("extensions") or node.get("extensions"):
        raise ValueError("Unsupported target primitive")
    attrs = primitive["attributes"]
    if "NORMAL" not in attrs:
        raise ValueError("Target has no explicit normals")
    if (doc["accessors"][attrs["POSITION"]]["componentType"] != 5126 or
            doc["accessors"][primitive["indices"]]["componentType"] not in (5123, 5125)):
        raise ValueError("Unsupported position or index type")
    p = attribute(doc, data, attrs["POSITION"], "VEC3", 3)
    n = attribute(doc, data, attrs["NORMAL"], "VEC3", 3)
    f = attribute(doc, data, primitive["indices"], "SCALAR", 1).reshape(-1, 3)
    if (len(p) != len(n) or len(f) > MAX_FACES or f.min() < 0 or f.max() >= len(p)
            or not np.isfinite(p).all() or not np.isfinite(n).all()
            or doc["accessors"][attrs["NORMAL"]]["componentType"] != 5126):
        raise ValueError("Invalid or oversized target mesh")
    # Use an independent scene graph importer for the composed transform.
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    transform, _ = scene.graph[name]
    a = transform[:3, :3]
    if not np.isfinite(transform).all() or abs(np.linalg.det(a)) < 1e-12:
        raise ValueError("Singular target transform")
    return trimesh.transform_points(p, transform), f, unit(n @ np.linalg.inv(a))


def compare(source, candidate, name):
    p, f, n = target_mesh(source, name)
    q, g, m = target_mesh(candidate, name)
    samples = np.unique(np.linspace(0, len(f)-1, min(SAMPLES, len(f)), dtype=int))
    points = p[f[samples]].mean(axis=1)
    expected = unit(n[f[samples]].mean(axis=1))
    # The proximity routines use absolute tolerances. Work in micrometres
    # about a local origin so millimetre-scale triangles remain well conditioned.
    origin = q.min(axis=0)
    scale = 1e6
    q_scaled = (q-origin)*scale
    mesh = trimesh.Trimesh(vertices=q_scaled, faces=g, process=False)
    rows = []
    # The naive nearest-surface routine is exact over target triangles.
    for index, point, normal in zip(samples, points, expected, strict=True):
        closest, distance, face = trimesh.proximity.closest_point_naive(mesh, ((point-origin)*scale)[None, :])
        weights = trimesh.triangles.points_to_barycentric(q_scaled[g[face]], closest)[0]
        if not np.isfinite(weights).all():
            raise ValueError("Degenerate nearest triangle")
        supplied = unit(weights @ m[g[face[0]]])
        distance_mm = float(distance[0]*1000/scale)
        angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(normal, supplied)), np.dot(normal, supplied)))
        rows.append(dict(source_face=int(index), candidate_face=int(face[0]), distance_mm=distance_mm,
                         normal_angle_deg=float(angle) if distance_mm <= MAX_DISTANCE_MM else None))
    angles = [r["normal_angle_deg"] for r in rows if r["normal_angle_deg"] is not None]
    return dict(status="sampled" if len(angles) == len(rows) else "partial" if angles else "unresolved",
                samples=len(rows), matched=len(angles), distance_cap_mm=MAX_DISTANCE_MM,
                max_distance_mm=max(r["distance_mm"] for r in rows),
                max_normal_angle_deg=max(angles, default=None), rows=rows)


def measure_return(source, candidate, name):
    try:
        return compare(source, candidate, name)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        return dict(status="unresolved", reason=str(exc), matched=0, max_normal_angle_deg=None)


def wrong_normals(source, name):
    """Synthetic control encoding a direct-transform normal in local coordinates."""
    doc, data = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == name and "mesh" in n]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    index = primitive["attributes"]["NORMAL"]
    normals = attribute(doc, data, index, "VEC3", 3)
    from scripts.screen_web_transform_hierarchy import PARENT, SCALE, CHILD
    a = PARENT.as_matrix() @ np.diag(SCALE) @ CHILD.as_matrix()
    changed = unit(unit(normals @ a.T) @ a).astype("<f4")
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    if accessor.get("byteOffset", 0) or "byteStride" in view or view["byteLength"] != changed.nbytes:
        raise ValueError("Expected tightly packed generated normals")
    start = view["byteOffset"]
    return encode(doc, data[:start]+changed.tobytes()+data[start+changed.nbytes:])


def controls():
    rows = {}
    for track in ("web", "app"):
        source, manifest = source_fixture(track)
        name = manifest["target"]
        rows[track] = dict(source_sha256=manifest["glb_sha256"], identity=compare(source, source, name),
                           direct_transform=compare(source, wrong_normals(source, name), name))
    return dict(schema="daedalus.beta_normal_hierarchy_controls.v1", tracks=rows,
                service_result_verified=False, spending_authorized=False)


def review_web(receipt, candidate):
    source, manifest = source_fixture("web")
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "web"
            or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != fixture.sha(source)
            or valid_sha(receipt.get("output_sha256")) != fixture.sha(candidate)):
        raise ValueError("WEB receipt identity mismatch")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing receipt identity")
    valid_sha(receipt.get("settings_sha256"))
    if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
        raise ValueError("Debit exceeds quote")
    amount(receipt.get("elapsed_seconds"))
    return dict(track="web", run_id=receipt["run_id"], source_sha256=fixture.sha(source),
                output_sha256=fixture.sha(candidate), evidence_authenticity_verified=False,
                measurement=measure_return(source, candidate, manifest["target"]))


def review_app(bundle, receipt, cloud_bytes, candidate, as_of):
    from scripts.review_app_planned_receipt import review as planned_review
    source, manifest = source_fixture("app")
    result = dict(track="app", status="review_required", measurement=None,
                  evidence_authenticity_verified=False, spending_authorized=False)
    try:
        if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "app"
                or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != fixture.sha(source)
                or valid_sha(receipt.get("output_sha256")) != fixture.sha(candidate)
                or valid_sha(receipt.get("cloud_receipt_sha256")) != fixture.sha(cloud_bytes)):
            raise ValueError("Identity mismatch")
        for key in ("run_id", "build", "preset", "receipt_reference", "cloud_session_id", "cloud_run_id"):
            if not isinstance(receipt.get(key), str) or not receipt[key].strip():
                raise ValueError("Missing receipt identity")
        valid_sha(receipt.get("settings_sha256"))
        if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
            raise ValueError("Debit exceeds quote")
        amount(receipt.get("elapsed_seconds"))
        cloud = json.loads(cloud_bytes)
        if cloud.get("session_id") != receipt["cloud_session_id"] or cloud.get("run_id") != receipt["cloud_run_id"]:
            raise ValueError("Cloud identity mismatch")
        checked = planned_review(bundle, receipt["cloud_session_id"], cloud, as_of)
        if checked["status"] != "declared_closed":
            return dict(result, blockers=checked["blockers"])
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        return dict(result, blockers=["invalid_or_mismatched_evidence"])
    return dict(result, status="declared_bound", run_id=receipt["run_id"], source_sha256=fixture.sha(source),
                output_sha256=fixture.sha(candidate), measurement=measure_return(source, candidate, manifest["target"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURN"))
    g.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if args.app and not args.plan_as_of:
        p.error("APP review requires --plan-as-of")
    if (args.web or args.app) and (args.web or args.app)[-1].stat().st_size > MAX_BYTES:
        p.error("Return exceeds local size limit")
    if args.web:
        r, c = args.web
        output = review_web(json.loads(r.read_bytes()), c.read_bytes())
    elif args.app:
        b, r, cloud, c = args.app
        output = review_app(json.loads(b.read_bytes()), json.loads(r.read_bytes()), cloud.read_bytes(),
                            c.read_bytes(), args.plan_as_of)
    else:
        output = controls()
    print(json.dumps(output, indent=2, allow_nan=False))
