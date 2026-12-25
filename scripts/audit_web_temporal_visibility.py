"""Measure source-projected pin visibility across sampled workcell poses."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays, nearby
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_web_occlusion_workcell import TARGET, digest, prepare

TIMES = (0., .25, .5, .75, 1.)
VIEWS_USED = ("elevated", "original")


def classify_rays(scene, name, eye, rays):
    static, pins = scene
    vertices, target = pins[name]
    blockers = nearby(np.concatenate([static, *(p[1] for n,p in pins.items() if n != name)]),
                      eye, vertices)
    out = []
    for _, ray, in_frame in rays:
        if not in_frame:
            out.append("outside_frame")
            continue
        hit = first_hit(target, eye, ray)
        if not np.isfinite(hit):
            out.append("target_miss")
        else:
            other = first_hit(blockers, eye, ray)
            out.append("occluded" if other < hit - 1e-7 else "visible")
    return out


def compare(candidate, times=TIMES, views=VIEWS_USED):
    times, views = tuple(times), tuple(views)
    if (not times or len(times)>9 or len(set(times))!=len(times)
            or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to nine distinct clip times in [0, 1]")
    if not views or len(set(views))!=len(views) or any(v not in VIEWS for v in views):
        raise ValueError("Expected distinct registered views")
    source, _ = prepare()
    result = dict(schema="daedalus.web_temporal_visibility.v1",source_sha256=digest(source),
                  supplied_sha256=digest(candidate),rows=[],
                  scope="Fixed source-projected 5x5 rays at listed times. Visibility between samples, "
                        "rendered coverage and camera calibration remain unassessed.")
    reference = geometry(source)
    try:
        supplied = geometry(candidate)
    except ValueError as exc:
        return dict(result,status="unresolved",reason=str(exc))
    for time in sorted(times):
        a, b = at_time(reference,time), at_time(supplied,time)
        for view in views:
            eye = np.asarray(VIEWS[view])
            rays = list(camera_rays(a[1][TARGET][0],eye))
            expected = classify_rays(a,TARGET,eye,rays)
            actual = classify_rays(b,TARGET,eye,rays)
            transitions = {}
            for x,y in zip(expected,actual,strict=True):
                key = x+"_to_"+y
                transitions[key] = transitions.get(key,0)+1
            result["rows"].append(dict(time_s=time,view=view,node=TARGET,transitions=transitions,
                                       source_visible=expected.count("visible"),
                                       supplied_visible=actual.count("visible")))
    return dict(result,status="measured")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?", help="Omit for the pinned synthetic source")
    p.add_argument("--omission-control", action="store_true")
    args = p.parse_args()
    if args.candidate and args.omission_control:
        p.error("Choose a candidate or the omission control")
    source, omitted = prepare()
    blob = args.candidate.read_bytes() if args.candidate else omitted if args.omission_control else source
    print(json.dumps(compare(blob), indent=2, allow_nan=False))
