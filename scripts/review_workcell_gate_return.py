"""Review gate and pallet motion in a manually supplied workcell return."""
import argparse
import hashlib
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation, Slerp

from scripts.prepare_animated_slide import parse
from scripts.prepare_workcell_gate_transfer import build
from scripts.review_app_planned_receipt import review as planned_review

NAMES = ("transfer-gate", "transfer-pallet")
SOURCE_SHA256 = "82c481d6a66053731e2b3de0df088d6dba9e0a589acbfd1839d7a0378562b22d"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def valid_digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def source_blob():
    blob = build("synchronized")
    if sha(blob) != SOURCE_SHA256:
        raise ValueError("Changed registered gate source")
    return blob


def read_scene(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, binary = parse(blob)
    if doc.get("extensionsRequired"):
        raise ValueError("Required glTF extensions are unsupported")
    if len(doc.get("buffers", [])) != 1 or "uri" in doc["buffers"][0] or any(
            "uri" in image for image in doc.get("images", [])):
        raise ValueError("External resources are unsupported")
    roots = set(doc["scenes"][doc.get("scene", 0)]["nodes"])
    clips = doc.get("animations", [])
    if len(clips) > 1:
        raise ValueError("Multiple clips are unsupported")
    clip = clips[0] if clips else dict(channels=[], samplers=[])

    def read(index, kind, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        offset = a.get("byteOffset", 0)
        size = a["count"] * width * 4
        if (a["componentType"] != 5126 or a["type"] != kind or "sparse" in a or
                a.get("normalized", False) or view["buffer"] != 0 or "byteStride" in view or
                offset < 0 or size > view["byteLength"]-offset):
            raise ValueError("Unsupported animation accessor")
        values = np.frombuffer(binary, dtype="<f4", count=a["count"]*width,
                               offset=view.get("byteOffset", 0)+offset).reshape(-1, width)
        if not len(values) or not np.isfinite(values).all():
            raise ValueError("Invalid animation values")
        return values

    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    result = {}
    indices = {}
    for name in NAMES:
        index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == name]
        node = doc["nodes"][index]
        if (index not in roots or any(index in n.get("children", []) for n in doc["nodes"])
                or any(k in node for k in ("matrix", "skin", "weights"))
                or node.get("scale", [1, 1, 1]) != [1, 1, 1]):
            raise ValueError("Expected independent rigid root")
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom]
        if not len(mesh.vertices) or not np.isfinite(mesh.vertices).all():
            raise ValueError("Invalid local geometry")
        bounds = mesh.bounds
        if np.any(bounds[1] <= bounds[0]):
            raise ValueError("Degenerate local bounds")
        translation = np.asarray(node.get("translation", [0, 0, 0]), dtype=float)
        rotation = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1]))
        if (not np.allclose(transform[:3, 3], translation, atol=1e-8, rtol=0)
                or not np.allclose(transform[:3, :3], rotation.as_matrix(), atol=1e-8, rtol=0)):
            raise ValueError("Unexpected scene transform")
        result[name] = dict(bounds=bounds, translation=translation, rotation=rotation, tracks={})
        indices[index] = name

    for channel in clip["channels"]:
        target = channel["target"]
        index, path = target.get("node"), target.get("path")
        if index not in indices:
            raise ValueError("Unexpected animated node")
        name = indices[index]
        expected = "rotation" if name == NAMES[0] else "translation"
        if path != expected or path in result[name]["tracks"]:
            raise ValueError("Unsupported or duplicate animation")
        sampler = clip["samplers"][channel["sampler"]]
        interpolation = sampler.get("interpolation", "LINEAR")
        if interpolation not in ("LINEAR", "STEP"):
            raise ValueError("Unsupported interpolation")
        times = read(sampler["input"], "SCALAR", 1)[:, 0].astype(float)
        values = read(sampler["output"], "VEC4" if path == "rotation" else "VEC3",
                      4 if path == "rotation" else 3).astype(float)
        if len(times) != len(values) or times[0] < 0 or np.any(np.diff(times) <= 0):
            raise ValueError("Invalid animation times")
        if path == "rotation" and not np.allclose(np.linalg.norm(values, axis=1), 1, atol=1e-5):
            raise ValueError("Invalid rotation quaternions")
        result[name]["tracks"][path] = (times, values, interpolation)
    return result


def pose(part, time):
    translation, rotation = part["translation"], part["rotation"]
    for path, (times, values, interpolation) in part["tracks"].items():
        t = float(np.clip(time, times[0], times[-1]))
        if interpolation == "STEP" or len(times) == 1:
            v = values[max(0, np.searchsorted(times, t, side="right")-1)]
            if path == "rotation":
                rotation = Rotation.from_quat(v)
            else:
                translation = v
        elif path == "rotation":
            rotation = Slerp(times, Rotation.from_quat(values))([t])[0]
        else:
            translation = np.array([np.interp(t, times, values[:, i]) for i in range(3)])
    matrix = rotation.as_matrix()
    if (not np.allclose(matrix[:, 1], [0, 1, 0], atol=1e-7, rtol=0)
            or not np.allclose(matrix[1, :], [0, 1, 0], atol=1e-7, rtol=0)):
        raise ValueError("Only rotation about world Y is supported")
    bounds = part["bounds"]
    center = translation + matrix @ bounds.mean(axis=0)
    half = (bounds[1]-bounds[0])/2
    return center, half, matrix, translation


def axis_gap(gate, pallet):
    a, ah, ar, _ = gate
    b, bh, br, _ = pallet
    axes = [ar[:, 0], ar[:, 1], ar[:, 2], br[:, 0], br[:, 1], br[:, 2]]
    return max(abs(float((b-a) @ axis)) - float(np.abs(ar.T @ axis) @ ah)
               - float(np.abs(br.T @ axis) @ bh) for axis in axes)


def measure(candidate):
    source = source_blob()
    result = dict(schema="daedalus.workcell_gate_return.v1", source_sha256=sha(source),
                  output_sha256=sha(candidate), samples=201,
                  scope="Sampled oriented local bounding boxes. Overlap is conservative for non-box meshes. "
                        "No continuous clearance, contact dynamics or service provenance is established.")
    try:
        ref, actual = read_scene(source), read_scene(candidate)
        bounds_error = max(float(np.max(np.abs(ref[n]["bounds"] - actual[n]["bounds"]))) * 1000
                           for n in NAMES)
        rows = []
        for tick in range(201):
            time = tick/200
            a = [pose(ref[n], time) for n in NAMES]
            b = [pose(actual[n], time) for n in NAMES]
            if not np.allclose(b[1][2], np.eye(3), atol=1e-7, rtol=0):
                raise ValueError("Pallet rotation is unsupported")
            rows.append(dict(time_s=time, source_axis_gap_mm=axis_gap(*a)*1000,
                output_axis_gap_mm=axis_gap(*b)*1000,
                gate_angle_error_deg=float(Rotation.from_matrix(a[0][2].T @ b[0][2]).magnitude()*180/math.pi),
                gate_origin_error_mm=float(np.linalg.norm(a[0][3]-b[0][3])*1000),
                pallet_translation_error_mm=float(np.linalg.norm(a[1][3]-b[1][3])*1000)))
        result.update(status="measured", rows=rows, max_local_bounds_error_mm=bounds_error,
                      overlapping_samples=sum(r["output_axis_gap_mm"] < 0 for r in rows),
                      changed_overlap_samples=sum((r["source_axis_gap_mm"] < 0) !=
                                                  (r["output_axis_gap_mm"] < 0) for r in rows))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def bind(receipt, candidate, track):
    if (receipt.get("schema") != "daedalus.workcell_gate_receipt.v1" or receipt.get("track") != track
            or receipt.get("status") != "completed" or receipt.get("source_sha256") != sha(source_blob())
            or receipt.get("output_sha256") != sha(candidate) or not valid_digest(receipt.get("settings_sha256"))
            or not all(isinstance(receipt.get(k), str) and receipt[k].strip() for k in ("run_id", "build"))):
        raise ValueError("Incomplete or mismatched receipt")
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("Candidate exceeds local limit")


def review_web(receipt, candidate):
    bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud_bytes, candidate, plan_as_of):
    result = dict(track="APP", status="review_required", blockers=[], measurement=None,
                  evidence_authenticity_verified=False, spending_authorized=False)
    if receipt.get("track") != "APP" or receipt.get("cloud_receipt_sha256") != sha(cloud_bytes):
        result["blockers"].append("track_or_cloud_hash_mismatch")
        return result
    try:
        cloud = json.loads(cloud_bytes)
        session = receipt.get("cloud_session_id")
        if not session or cloud.get("session_id") != session:
            result["blockers"].append("cloud_session_mismatch")
            return result
        planned = planned_review(bundle, session, cloud, plan_as_of)
        if planned["status"] != "declared_closed":
            result["blockers"].extend(planned["blockers"] or ["closure_unverified"])
            return result
        bind(receipt, candidate, "APP")
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        result["blockers"].append("invalid_or_mismatched_evidence")
        return result
    result.update(status="declared_bound", run_id=receipt["run_id"], measurement=measure(candidate))
    return result


def controls():
    return dict(schema="daedalus.workcell_gate_return_controls.v1", synthetic=True,
                identity=measure(build("synchronized")), delayed=measure(build("late")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
