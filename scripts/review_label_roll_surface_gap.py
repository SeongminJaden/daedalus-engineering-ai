"""Sample bidirectional vertex-to-surface distances during label-roll motion."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.review_label_roll_jaw_clearance import JAWS, SPOOL
from scripts.review_workcell_label_roll import mesh_at
from scripts.screen_label_roll_motion_camera import TIMES, offsets

MAX_VERTICES = 1024
MAX_FACES = 20000
MAX_TRIANGLE_QUERIES = 10_000_000


def directed_gap(a, b, shift_a, shift_b):
    """Return a sampled surface-distance upper bound and its witness."""
    if not len(a.vertices) or not len(b.faces) or len(b.faces) > MAX_FACES:
        raise ValueError("Empty or oversized surface")
    ids = np.linspace(0, len(a.vertices)-1, min(MAX_VERTICES, len(a.vertices)), dtype=int)
    points = np.asarray(a.vertices)[ids] + shift_a - shift_b
    chunks = [trimesh.proximity.closest_point_naive(b, points[i:i+16]) for i in range(0, len(points), 16)]
    closest, distances, faces = (np.concatenate([chunk[k] for chunk in chunks]) for k in range(3))
    if not np.isfinite(distances).all():
        raise ValueError("Nonfinite surface distance")
    i = int(np.argmin(distances))
    return dict(distance_mm=float(distances[i]*1000), vertex_id=int(ids[i]),
                opposing_face_id=int(faces[i]), point_m=(points[i]+shift_b).tolist(),
                closest_m=(closest[i]+shift_b).tolist(), sampled_vertices=len(ids))


def measure(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    if contract(blob) != "within_contract":
        raise ValueError("Changed animation contract")
    doc, _ = parse(blob)
    for name in (SPOOL, *JAWS):
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if (node.get("translation", [0, 0, 0]) != [0, 0, 0] or node.get("children")
                or node.get("skin") is not None or node.get("extensions")):
            raise ValueError("Unsupported mesh frame")
        mesh_doc = doc["meshes"][node["mesh"]]
        if mesh_doc.get("weights") or any(p.get("targets") for p in mesh_doc["primitives"]):
            raise ValueError("Unsupported morph geometry")
    import io
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = {n: mesh_at(scene, n) for n in (SPOOL, *JAWS)}
    if any(m is None or not np.isfinite(m.vertices).all() for m in meshes.values()):
        raise ValueError("Missing or invalid named mesh")
    if any(len(m.faces) > MAX_FACES for m in meshes.values()):
        raise ValueError("Oversized named mesh")
    queries = len(TIMES) * sum(min(MAX_VERTICES, len(meshes[a].vertices)) * len(meshes[b].faces)
                              for jaw in JAWS for a, b in ((SPOOL, jaw), (jaw, SPOOL)))
    if queries > MAX_TRIANGLE_QUERIES:
        raise ValueError("Surface query budget exceeded")
    rows = {n: [] for n in JAWS}
    for time in TIMES:
        shift = offsets(blob, time)
        for jaw in JAWS:
            a = directed_gap(meshes[SPOOL], meshes[jaw], shift[SPOOL], shift[jaw])
            b = directed_gap(meshes[jaw], meshes[SPOOL], shift[jaw], shift[SPOOL])
            direction, witness = min((("spool_to_jaw", a), ("jaw_to_spool", b)),
                                     key=lambda pair: pair[1]["distance_mm"])
            rows[jaw].append(dict(time_s=time, direction=direction, **witness))
    return rows


def compare(candidate):
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed reference")
    reference = measure(source)
    result = dict(schema="daedalus.label_roll_sampled_surface_gap.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), source=reference, service_provenance_verified=False,
                  scope="Bidirectional sampled vertex-to-surface distances at five times. "
                        "An upper bound on surface distance at each time. Edge crossings, penetration "
                        "and continuous motion are unmeasured.")
    try:
        actual = measure(candidate)
        minima = {n: min(r["distance_mm"] for r in actual[n]) - min(r["distance_mm"] for r in reference[n])
                  for n in JAWS}
        return dict(result, status="compared", candidate=actual, delta_sampled_minimum_mm=minima)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc))


def shifted_jaw_control():
    doc, data = parse(build())
    node = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == JAWS[1])
    clip = doc["animations"][0]
    channel = next(c for c in clip["channels"] if c["target"]["node"] == node)
    accessor = doc["accessors"][clip["samplers"][channel["sampler"]]["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    binary = bytearray(data)
    xyz = np.frombuffer(binary, dtype="<f4", count=accessor["count"]*3,
                        offset=view.get("byteOffset", 0)+accessor.get("byteOffset", 0)).reshape(-1, 3)
    xyz[:, 0] -= .060
    accessor["min"], accessor["max"] = xyz.min(axis=0).tolist(), xyz.max(axis=0).tolist()
    return encode(doc, bytes(binary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--candidate", type=Path)
    g.add_argument("--controls", action="store_true")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    if args.controls:
        out = dict(synthetic=True, identity=compare(build()), shifted_jaw=compare(shifted_jaw_control()))
    else:
        out = compare(args.candidate.read_bytes())
    print(json.dumps(out, indent=2, allow_nan=False))
