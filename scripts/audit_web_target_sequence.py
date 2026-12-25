"""Compare source-focused target visibility at registered animation times."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_target_raster import TARGET, VIEWS_USED, compare
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build
from scripts.prepare_web_threaded_fixture import digest

TIMES = (0., .25, .5, .75, 1.)


def freeze_target(blob):
    doc, data = parse(blob)
    clip, = doc["animations"]
    targets = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == TARGET]
    if len(targets) != 1:
        raise ValueError("Ambiguous target")
    channels = clip["channels"]
    selected = [c for c in channels if c["target"] == dict(node=targets[0], path="translation")]
    if len(selected) != 1 or len(channels) < 2:
        raise ValueError("Expected target and independent motion channels")
    clip["channels"] = [c for c in channels if c is not selected[0]]
    return encode(doc, data)


def audit(candidate):
    source, _ = build()
    samples = [compare(candidate, time) for time in TIMES]
    views = {}
    for view in VIEWS_USED:
        rows = [s.get("views", {}).get(view) for s in samples]
        if any(r is None for r in rows):
            views[view] = dict(status="unresolved", worst_time_s=None, max_lost_fraction=None)
            continue
        visible = [(t, r) for t,r in zip(TIMES, rows, strict=True) if r["source_target_cells"] > 0]
        if not visible:
            views[view] = dict(status="no_source_visibility", worst_time_s=None, max_lost_fraction=None)
            continue
        time, worst = max(visible, key=lambda pair: pair[1]["lost_target_cells"]/pair[1]["source_target_cells"])
        views[view] = dict(status="measured", worst_time_s=time,
                           max_lost_fraction=worst["lost_target_cells"]/worst["source_target_cells"],
                           source_visible_samples=len(visible),
                           total_lost_cells=sum(r["lost_target_cells"] for r in rows),
                           total_gained_cells=sum(r["gained_target_cells"] for r in rows))
    return dict(schema="daedalus.web_target_sequence.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), target=TARGET, times_s=list(TIMES),
                views=views, samples=samples,
                scope="Discrete source-target crops and opaque depth only. No continuous visibility or rendered detection.")


def controls():
    source, _ = build()
    return dict(schema="daedalus.web_target_sequence_controls.v1",
                identity=audit(source), frozen_target=audit(freeze_target(source)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(), indent=2, allow_nan=False))
