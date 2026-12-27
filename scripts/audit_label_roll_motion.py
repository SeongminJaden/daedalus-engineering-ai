"""Compare authored label-roll translation channels over the full source clip."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_animated_slide import parse
from scripts.prepare_workcell_label_roll_motion import TRACKS, TIMES, build, sha

MAX_BYTES = 256 * 1024 * 1024


def contract(blob):
    doc, _ = parse(blob)
    clips = doc.get("animations", [])
    if len(clips) > 1:
        return "multiple_clips"
    actual = Counter()
    for c in clips[0]["channels"] if clips else []:
        target = c.get("target", {})
        i = target.get("node")
        if type(i) is not int or not 0 <= i < len(doc["nodes"]):
            return "invalid_target"
        actual[(doc["nodes"][i].get("name"), target.get("path"))] += 1
    expected = Counter((name, "translation") for name in TRACKS)
    return "within_contract" if actual == expected else "review_contract"


def compare(candidate, source=None):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    if source is None:
        source, _ = build()
    state = contract(candidate)
    result = dict(schema="daedalus.label_roll_motion_review.v1", source_sha256=sha(source),
                  candidate_sha256=sha(candidate), channel_contract=state, tracks={},
                  service_provenance_verified=False,
                  scope="Root translation only over source seconds 0–2. Geometry, playback, contact and rendering unverified.")
    try:
        ref, got = tracks(source, TRACKS), tracks(candidate, TRACKS)
    except (ValueError, IndexError, KeyError) as exc:
        return dict(result, status="unresolved", reason=str(exc))
    for name in TRACKS:
        a, b = ref[name], got[name]
        if a is None or b is None:
            result["tracks"][name] = dict(status="unresolved_correspondence", max_error_mm=None)
            continue
        times = sorted({0., 2., *(float(t) for t in a[1] if 0 <= t <= 2),
                        *(float(t) for t in b[1] if 0 <= t <= 2)})
        def value(row):
            return np.column_stack([np.interp(times, row[1], row[2][:, i]) for i in range(3)])
        error = np.linalg.norm(value(a)-value(b), axis=1)*1000
        worst = int(np.argmax(error))
        duration = float(b[1][-1]) if b[0] == "linear" else None
        status = ("static_without_channel" if duration is None else
                  "changed_start" if abs(float(b[1][0])) > 1e-6 else
                  "changed_duration" if abs(duration-2.) > 1e-6 else "linear")
        result["tracks"][name] = dict(status=status, duration_s=duration, max_error_mm=float(error[worst]),
                                      worst_time_s=times[worst])
    result["status"] = ("compared" if state == "within_contract" and
                        all(r["status"] == "linear" for r in result["tracks"].values()) else "review_required")
    return result


def source_screen():
    import io
    import trimesh
    from scripts.prepare_complex_workcell_motion import SOURCE
    from scripts.review_workcell_label_roll import mesh_at
    from scripts.screen_workcell_label_roll_axial import screen
    _, static = build()
    scene = trimesh.load_scene(io.BytesIO(static), file_type="glb", process=False)
    spool = mesh_at(scene, "label-roll-spool")
    shaft = mesh_at(scene, "label-roll-arbor")
    pedestal = mesh_at(scene, "label-roll-pedestal")
    axial = screen(spool, shaft)
    if axial["status"] != "bounded":
        raise ValueError("Source axial bound unavailable")
    # X and Y bounds are linear between knots, so endpoint extrema suffice.
    gaps = {}
    for side, sign in (("left", -1), ("right", 1)):
        jaw = mesh_at(scene, "label-roll-jaw-" + side)
        offsets = np.asarray(TRACKS["label-roll-jaw-" + side])
        roll = np.asarray(TRACKS["label-roll-spool"])
        if sign < 0:
            distance = spool.bounds[0,0]+roll[:,0] - (jaw.bounds[1,0]+offsets[:,0])
        else:
            distance = jaw.bounds[0,0]+offsets[:,0] - (spool.bounds[1,0]+roll[:,0])
        gaps[side] = float(distance.min()*1000)
    vertical = min(float((spool.bounds[0,1]+min(p[1] for p in TRACKS["label-roll-spool"])
                          - pedestal.bounds[1,1])*1000),
                   *(float((mesh_at(scene, "label-roll-jaw-"+side).bounds[0,1]+
                            min(p[1] for p in TRACKS["label-roll-jaw-"+side])-pedestal.bounds[1,1])*1000)
                     for side in ("left", "right")))
    base_max_x = trimesh.load_scene(SOURCE, process=False).bounds[1, 0]
    fixture_min_x = min(mesh_at(scene, name).bounds[0, 0] +
                        min(p[0] for p in TRACKS.get(name, [(0, 0, 0)]))
                        for name in ("label-roll-bench", "label-roll-pedestal", "label-roll-arbor",
                                     "label-roll-spool", "label-roll-jaw-left", "label-roll-jaw-right"))
    return dict(source_sha256=sha(static), shaft_radial_surface_margin_um=axial["radial_surface_margin_um"],
                min_jaw_spool_x_gap_mm=gaps, min_moving_pedestal_y_gap_mm=vertical,
                min_fixture_base_x_gap_mm=float((fixture_min_x-base_max_x)*1000),
                scope="Conservative axis-aligned gaps for the authored translations. The fixed-axis radial "
                      "bound covers the source spool profile. No contact, grasp or dynamic simulation.")


def controls():
    motion, static = build()
    return dict(schema="daedalus.label_roll_motion_controls.v1", source_screen=source_screen(),
                identity=compare(motion), frozen=compare(static), synthetic=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if args.controls else compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
