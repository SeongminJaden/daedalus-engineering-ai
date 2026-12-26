"""Compare two-pin capture readiness on the registered workcell camera rays."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays, nearby
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest
from scripts.screen_workcell_capture_times import TIMES

VIEW = "elevated"


def displacement(track, time):
    _, keys, xyz = track
    position = np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])
    return float(np.linalg.norm(position-xyz[0])*1000)


def visible_count(scene, name, eye, rays):
    static, pins = scene
    vertices, target = pins[name]
    blockers = nearby(np.concatenate([static, *(p[1] for n, p in pins.items() if n != name)]),
                      eye, vertices)
    count = 0
    for _, ray, in_frame in rays:
        if not in_frame:
            continue
        hit = first_hit(target, eye, ray)
        if np.isfinite(hit) and first_hit(blockers, eye, ray) >= hit - 1e-7:
            count += 1
    return count


def compare(candidate, times=TIMES, reference=None):
    times = tuple(times)
    if (not times or len(times) > 9 or len(set(times)) != len(times)
            or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to nine distinct times in [0, 1]")
    source = build()[0] if reference is None else reference
    report = dict(schema="daedalus.web_capture_return.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), view=VIEW, times_s=sorted(times),
                  criteria=dict(min_visible_rays=15, grid_rays=25, min_displacement_mm=10),
                  scope="Fixed source-projected rays and root displacement at discrete times. "
                        "Opaque triangles only. No rendered detection, continuous exposure or service result.")
    try:
        baseline, supplied = geometry(source), geometry(candidate)
        ref_tracks, got_tracks = tracks(source), tracks(candidate)
        eye = np.asarray(VIEWS[VIEW])
        rows = []
        for t in sorted(times):
            a, b = at_time(baseline, t), at_time(supplied, t)
            for name in TRACKS:
                rays = list(camera_rays(a[1][name][0], eye))
                av, bv = visible_count(a, name, eye, rays), visible_count(b, name, eye, rays)
                ad, bd = displacement(ref_tracks[name], t), displacement(got_tracks[name], t)
                rows.append(dict(time_s=t, node=name, source_visible=av, supplied_visible=bv,
                                 source_displacement_mm=ad, supplied_displacement_mm=bd,
                                 source_ready=av >= 15 and ad >= 10,
                                 supplied_ready=bv >= 15 and bd >= 10))
        ready = lambda prefix: [t for t in sorted(times) if all(r[prefix+"_ready"] for r in rows if r["time_s"] == t)]
        a, b = ready("source"), ready("supplied")
        report.update(status="measured", rows=rows, source_ready_times_s=a, supplied_ready_times_s=b,
                      lost_times_s=sorted(set(a)-set(b)), added_times_s=sorted(set(b)-set(a)))
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def controls():
    from scripts.audit_web_single_pin_channel import drop_channel
    source, _ = build()
    return dict(schema="daedalus.web_capture_controls.v1", identity=compare(source),
                dropped_second_pin=compare(drop_channel(source, "pin-01-0")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
