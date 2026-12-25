"""Measure root translation jumps and timing error for LINEAR and STEP clips."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest


def decode(blob):
    doc, data = parse(blob)
    clips = doc.get("animations", [])
    if len(clips) != 1:
        raise ValueError("Expected one clip")
    clip = clips[0]
    modes = {}
    for channel in clip["channels"]:
        sampler = clip["samplers"][channel["sampler"]]
        mode = sampler.get("interpolation", "LINEAR")
        if mode not in ("LINEAR", "STEP"):
            raise ValueError("Unsupported interpolation")
        if channel["target"]["path"] == "translation":
            modes[doc["nodes"][channel["target"]["node"]]["name"]] = mode
    for sampler in clip["samplers"]:
        sampler["interpolation"] = "LINEAR"
    # Reuse the strict root, accessor and correspondence checks.
    return tracks(encode(doc, data)), modes


def value(track, mode, time, left=False):
    _, keys, xyz = track
    if mode == "STEP":
        index = np.searchsorted(keys, time, side="left" if left else "right")-1
        return xyz[max(0, index)]
    return np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])


def compare(candidate):
    source, _ = build()
    ref, rm = decode(source)
    supplied, sm = decode(candidate)
    rows = {}
    for name in TRACKS:
        a, b = ref[name], supplied[name]
        if a is None or b is None:
            rows[name] = dict(status="unresolved")
            continue
        am, bm = rm.get(name, "LINEAR"), sm.get(name, "LINEAR")
        times = sorted({0., 1., *(float(t) for t in a[1] if 0 < t < 1),
                        *(float(t) for t in b[1] if 0 < t < 1)})
        errors = [(float(np.linalg.norm(value(a, am, t, left)-value(b, bm, t, left))*1000), t)
                  for t in times for left in (False, True) if t > 0 or not left]
        jump = max((float(np.linalg.norm(value(b, bm, t)-value(b, bm, t, True))*1000)
                    for t in times if t > 0), default=0.)
        error, time = max(errors)
        rows[name] = dict(status="measured", interpolation=bm, max_error_mm=error,
                          worst_time_s=time, max_jump_mm=jump)
    return dict(schema="daedalus.web_interpolation.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), tracks=rows,
                scope="Root translations over the registered clip. One-sided key limits are "
                      "included. No rendered playback or physical motion is measured.")


def step_control(source):
    doc, data = parse(source)
    clip, = doc["animations"]
    node, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == list(TRACKS)[1]]
    channel, = [c for c in clip["channels"] if c["target"] == dict(node=node, path="translation")]
    sampler = dict(clip["samplers"][channel["sampler"]], interpolation="STEP")
    clip["samplers"].append(sampler)
    channel["sampler"] = len(clip["samplers"])-1
    return encode(doc, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = build()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identity=compare(source), step=compare(step_control(source)))
    print(json.dumps(result, indent=2, allow_nan=False))
