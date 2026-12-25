"""Screen a rotary witness against an axis-aligned fixed guard."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse, encode
from scripts.web_indexer_fixture import fixture, poses, digest, TIMES, WITNESS

GUARD = "indexer-guard"
RADIUS = .008
SCREEN_MM = .1


def guard_bounds(blob):
    doc, _ = parse(blob)
    nodes = doc["nodes"]
    ids = [i for i,n in enumerate(nodes) if n.get("name") == GUARD]
    if len(ids) != 1:
        raise ValueError("Missing or ambiguous guard")
    i = ids[0]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    if i not in roots or any(i in n.get("children", []) for n in nodes):
        raise ValueError("Expected fixed root guard")
    if any(c["target"].get("node") == i for clip in doc.get("animations", []) for c in clip["channels"]):
        raise ValueError("Animated guard unsupported")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    frame, name = scene.graph[GUARD]
    mesh = scene.geometry[name].copy().apply_transform(frame)
    vertices = np.asarray(mesh.vertices)
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    # Only a world-axis-aligned box is supported by the distance calculation.
    on_corner = np.isclose(vertices, lo, atol=1e-7, rtol=0) | np.isclose(vertices, hi, atol=1e-7, rtol=0)
    if not on_corner.all() or len(np.unique(np.round(vertices, 7), axis=0)) != 8 or not mesh.is_watertight:
        raise ValueError("Expected a closed axis-aligned guard box")
    return lo, hi


def gaps(blob):
    rotations, centers = poses(blob)
    # The witness must retain the source's upright cylindrical frame.
    if not np.allclose(rotations.apply([0, 1, 0]), [0, 1, 0], atol=1e-6):
        raise ValueError("Tilted witness unsupported")
    lo, hi = guard_bounds(blob)
    center, half = (lo+hi)/2, (hi-lo)/2
    rows = []
    for t, point in zip(TIMES, centers, strict=True):
        q = np.abs(point[[0, 2]]-center[[0, 2]]) - half[[0, 2]]
        signed_box_distance = np.linalg.norm(np.maximum(q, 0)) + min(float(q.max()), 0.)
        vertical_overlap = abs(point[1]-center[1]) <= half[1] + .009
        rows.append(dict(time=t, radial_gap_mm=float((signed_box_distance-RADIUS)*1000),
                         vertical_overlap=bool(vertical_overlap)))
    return rows


def compare(candidate, source=None):
    source = fixture(guarded=True) if source is None else source
    result = dict(schema="daedalus.web_indexer_guard_clearance.v1",
                  source_sha256=digest(source), supplied_sha256=digest(candidate),
                  screen_mm=SCREEN_MM,
                  scope="Five sampled nominal upright witness-cylinder envelopes against a fixed box. "
                        "No mesh fidelity, continuous clearance or service result is established.")
    try:
        a, b = gaps(source), gaps(candidate)
        rows = []
        for x,y in zip(a,b,strict=True):
            error = abs(x["radial_gap_mm"]-y["radial_gap_mm"])
            rows.append(dict(time=x["time"], source_gap_mm=x["radial_gap_mm"],
                             supplied_gap_mm=y["radial_gap_mm"], error_mm=error,
                             source_vertical_overlap=x["vertical_overlap"],
                             supplied_vertical_overlap=y["vertical_overlap"]))
        result.update(samples=rows, status="within_screen" if all(
            r["error_mm"] <= SCREEN_MM and r["source_vertical_overlap"] == r["supplied_vertical_overlap"]
            for r in rows) else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def moved_guard(source):
    doc, raw = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == GUARD]
    node["translation"][2] += .002
    return encode(doc, raw)


def controls():
    source = fixture(guarded=True)
    return dict(schema="daedalus.web_indexer_guard_controls.v1",
                identity=compare(source, source), shifted_guard=compare(moved_guard(source), source))


def proposal():
    from scripts.beta_input_index import archived_scene_matches, web_sources
    source = fixture(guarded=True)
    history = web_sources()
    sha = digest(source)
    return dict(schema="daedalus.web_indexer_guard_proposal.v1", source_sha256=sha,
                bytes=len(source), archived_jobs_checked=len(history),
                exact_matches=sorted(j for j,h in history.items() if h == sha),
                archived_scene_check=archived_scene_matches(source, history),
                question="Does optimization preserve the guarded rotary witness clearance?",
                live_job_list_verified=False, submission_authorized=False,
                scope="Synthetic workcell. Verify live jobs, quote and balance before any submission.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.candidate and args.output:
        p.error("Choose a candidate or a new output file")
    if args.output:
        with args.output.open("xb") as out:
            out.write(fixture(guarded=True))
        raise SystemExit(0)
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else
                     dict(proposal=proposal(), **controls()), indent=2, allow_nan=False))
