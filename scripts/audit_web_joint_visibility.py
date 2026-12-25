"""Screen simultaneous moving-pin visibility in fixed source-focused crops."""
import argparse
import json
import math
import struct
from pathlib import Path

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_capture_return import displacement
from scripts.audit_web_scene_raster import crop, projected, raster
from scripts.audit_web_target_raster import VIEWS_USED, pose_parts
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest

TIMES = (.25, .5, .75)
MIN_CELLS = 1000
MIN_RETAINED = .8
MIN_DISPLACEMENT_MM = 10.


def audit(candidate, times=TIMES):
    times = tuple(times)
    if (not times or len(times) > 9 or len(set(times)) != len(times)
            or any(not math.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to nine distinct times in [0, 1]")
    times = tuple(sorted(times))
    source, _ = build()
    report = dict(schema="daedalus.web_joint_visibility.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), times_s=list(times),
                  criteria=dict(min_target_cells=MIN_CELLS, min_retained_fraction=MIN_RETAINED,
                                min_displacement_mm=MIN_DISPLACEMENT_MM),
                  scope="Discrete opaque target-crop samples. Thresholds are local controls, "
                        "not rendered detection or WEB performance.")
    try:
        source_tracks, supplied_tracks = tracks(source), tracks(candidate)
        if any(source_tracks[n] is None or supplied_tracks[n] is None for n in TRACKS):
            raise ValueError("Unresolved pin correspondence")
        rows = []
        for t in times:
            a, b = pose_parts(source, t), pose_parts(candidate, t)
            labels = {name:i for i,name in enumerate(sorted(a.keys() | b.keys()))}
            for view in VIEWS_USED:
                pa, pb = projected(a, VIEWS[view]), projected(b, VIEWS[view])
                for name in TRACKS:
                    if name not in pa:
                        raise ValueError("Missing source target")
                    bounds = crop({name: pa[name]})
                    _, la = raster(pa, bounds, labels)
                    _, lb = raster(pb, bounds, labels)
                    am, bm = la == labels[name], lb == labels[name]
                    source_count, retained = int(am.sum()), int((am & bm).sum())
                    ad = displacement(source_tracks[name], t)
                    bd = displacement(supplied_tracks[name], t)
                    ready = source_count >= MIN_CELLS and ad >= MIN_DISPLACEMENT_MM
                    supplied_ready = (retained >= MIN_CELLS and
                                      retained >= MIN_RETAINED * source_count and bd >= MIN_DISPLACEMENT_MM)
                    rows.append(dict(time_s=t, view=view, target=name, source_cells=source_count,
                                     supplied_cells=int(bm.sum()), retained_cells=retained,
                                     source_displacement_mm=ad, supplied_displacement_mm=bd,
                                     source_ready=ready, supplied_ready=supplied_ready))
        ready_times = {}
        for view in VIEWS_USED:
            ready_times[view] = {}
            for prefix in ("source", "supplied"):
                ready_times[view][prefix] = [t for t in times if all(
                    r[prefix+"_ready"] for r in rows if r["view"] == view and r["time_s"] == t)]
        report.update(status="measured", rows=rows, joint_ready_times_s=ready_times)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def controls():
    from scripts.audit_web_scene_raster import remove_node
    source, _ = build()
    return dict(schema="daedalus.web_joint_visibility_controls.v1", identity=audit(source),
                omitted_second_pin=audit(remove_node(source, "pin-01-0")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
