"""Compare sampled lip visibility for a supplied label-roll motion GLB."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import SOURCE
from scripts.prepare_workcell_label_roll import CENTER
from scripts.prepare_workcell_label_roll_motion import TRACKS, build, sha
from scripts.review_workcell_label_roll import mesh_at
from scripts.screen_label_roll_motion_camera import CAMERAS, TIMES, offsets, view_samples

FIXTURE = ("label-roll-bench", "label-roll-pedestal", "label-roll-arbor",
           "label-roll-spool", "label-roll-jaw-left", "label-roll-jaw-right")
SURFACE_TOL_M = 1e-6


def scene_parts(blob):
    doc, _ = parse(blob)
    for name in TRACKS:
        nodes = [n for n in doc["nodes"] if n.get("name") == name]
        if len(nodes) != 1 or nodes[0].get("translation", [0,0,0]) != [0,0,0]:
            raise ValueError("Unresolved animated mesh frame")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = {name:mesh_at(scene,name) for name in FIXTURE}
    if any(m is None for m in meshes.values()):
        raise ValueError("Missing fixture geometry")
    base_max = -np.inf
    for name in scene.graph.nodes_geometry:
        if name in FIXTURE:
            continue
        transform, geom = scene.graph[name]
        corners = trimesh.transform_points(trimesh.bounds.corners(scene.geometry[geom].bounds), transform)
        base_max = max(base_max, float(corners[:,0].max()))
    return meshes, base_max


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    result = dict(schema="daedalus.label_roll_motion_camera_review.v1", source_sha256=sha(source),
                  candidate_sha256=sha(candidate), service_provenance_verified=False,
                  surface_tolerance_m=SURFACE_TOL_M, views={},
                  scope="Fixed pinhole views and sampled source lip points. Candidate samples require "
                        "a nearby spool surface. No rendered detection or physical camera measurement.")
    if contract(candidate) != "within_contract" and parse(candidate)[0].get("animations"):
        return dict(result, status="unresolved", reason="changed_channel_contract")
    try:
        sm, sb = scene_parts(source)
        cm, cb = scene_parts(candidate)
        source_base = float(trimesh.load_scene(SOURCE, process=False).bounds[1,0])
        if sb > source_base+1e-6:
            raise ValueError("Changed source base")
        for view, eye in CAMERAS.items():
            rows = []
            for time in TIMES:
                sa, ca = offsets(source,time), offsets(candidate,time)
                a = view_samples(sm, sa, eye, sb)
                b = view_samples(cm, ca, eye, cb)
                angles = np.arange(16)*(2*np.pi/16)
                points = CENTER + np.column_stack((.0105*np.cos(angles), np.full(16,.885),
                                                   .0105*np.sin(angles))) + ca["label-roll-spool"]
                moved_spool = cm["label-roll-spool"].copy().apply_translation(ca["label-roll-spool"])
                _, distances, _ = trimesh.proximity.closest_point_naive(moved_spool, points)
                samples = []
                for x,y,d in zip(a["samples"],b["samples"],distances,strict=True):
                    if x["status"] != "sampled" or y["status"] != "sampled" or d > SURFACE_TOL_M:
                        samples.append(dict(status="unresolved", surface_distance_m=float(d)))
                        continue
                    av = x["in_frame"] and x["blocker"] is None
                    bv = y["in_frame"] and y["blocker"] is None
                    samples.append(dict(status="sampled", source_visible=av, candidate_visible=bv,
                                        candidate_blocker=y["blocker"],
                                        pixel_error=float(np.linalg.norm(np.array(x["pixel_xy"])-y["pixel_xy"]))))
                rows.append(dict(time_s=time, lost_visible=sum(r.get("source_visible",False) and
                                  not r.get("candidate_visible",False) for r in samples if r["status"]=="sampled"),
                                 gained_visible=sum(r.get("candidate_visible",False) and
                                  not r.get("source_visible",False) for r in samples if r["status"]=="sampled"),
                                 unresolved=sum(r["status"]=="unresolved" for r in samples),
                                 samples=samples))
            result["views"][view] = rows
    except (ValueError, KeyError, IndexError) as exc:
        return dict(result, status="unresolved", reason=str(exc), views={})
    return dict(result, status="compared")


def controls():
    motion, static = build()
    return dict(schema="daedalus.label_roll_motion_camera_controls.v1", synthetic=True,
                identity=compare(motion), frozen=compare(static))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    a = p.parse_args()
    if a.candidate and a.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if a.controls else compare(a.candidate.read_bytes()), indent=2, allow_nan=False))
