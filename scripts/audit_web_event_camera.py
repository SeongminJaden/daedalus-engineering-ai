"""Sample joint camera visibility at source lift-event boundaries and midpoints."""
import argparse
import json
import math
from pathlib import Path

from scripts.audit_web_joint_visibility import audit as joint
from scripts.audit_web_pin_timing import events
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest

THRESHOLD_MM = 15.


def event_times(timing):
    intervals = timing["intervals_s"]
    if set(intervals) != set(TRACKS) or any(v is None for v in intervals.values()):
        raise ValueError("Unresolved source lift events")
    boundaries = sorted({float(t) for spans in intervals.values() for span in spans for t in span})
    if not boundaries or any(not math.isfinite(t) or not 0 <= t <= 1 for t in boundaries):
        raise ValueError("Invalid source lift events")
    times = sorted({0., 1., *boundaries, *((a+b)/2 for a,b in zip(boundaries, boundaries[1:]))})
    if len(times) > 9:
        raise ValueError("Event sample budget exceeded")
    return times


def audit(candidate):
    source, _ = build()
    reference = events(source, THRESHOLD_MM / 1000)
    actual = events(candidate, THRESHOLD_MM / 1000)
    times = event_times(reference)
    visibility = joint(candidate, times)
    if visibility["source_sha256"] != digest(source) or visibility["supplied_sha256"] != digest(candidate):
        raise ValueError("Visibility identity mismatch")
    return dict(schema="daedalus.web_event_camera.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), threshold_mm=THRESHOLD_MM, times_s=times,
                source_events=reference, supplied_events=actual, visibility=visibility,
                status=visibility["status"], scope="Source-derived event samples of opaque target crops. "
                "Threshold crossings and midpoints do not bound visibility between samples. "
                "The 15 mm threshold is illustrative.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    source, _ = build()
    print(json.dumps(audit(args.candidate.read_bytes() if args.candidate else source), indent=2, allow_nan=False))
