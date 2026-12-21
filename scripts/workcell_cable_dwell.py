"""Sampling-phase sensitivity of a sustained-contact label for cable 2."""
import hashlib
import json
from math import floor

from scripts.workcell_cable_sweep import ROOT

MIXED = "90e7e7bdade3148a814b0a7982c7a0858435a0499dc2204d21ceebf3ad29d392"
ISOLATED = "876fd073e6ed1d832b2b4b236537ce9f22fdc5ebe3267966492406ddd40de3c9"


def archive(name, digest):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Changed cable sweep")
    return json.loads(raw)


def label(intervals, hz, required=5):
    if not intervals:
        return dict(contact=False, duration_ms=0., min_hits=0, max_hits=0, phase_fraction=0.)
    (start, end), = intervals
    if not 0 <= start < end or hz <= 0 or required < 1:
        raise ValueError("Invalid interval or sampling rule")
    length = end-start
    # For a closed interval an exact endpoint alignment may add one hit.
    ticks = length*hz
    return dict(contact=True, duration_ms=1000*length, min_hits=floor(ticks),
                max_hits=floor(ticks)+1, phase_fraction=min(1., max(0., ticks-(required-1))))


def study():
    mixed = archive("workcell-web-400-cable-sweep.json", MIXED)
    isolated = archive("cable-web-619.json", ISOLATED)
    cases = {k:{s["clearance_um"]:s["intervals_s"] for s in v["sweeps"]}
             for k, v in isolated.items()}
    for model, key in (("source", "source"), ("export", "job_400")):
        sweeps = {}
        for row in mixed["rows"]:
            if row["model"] == model:
                lane, = [r for r in row["lanes"] if r["cable"] == 2]
                sweeps[row["nominal_clearance_um"]] = lane["intervals_s"]
        if model == "source" and sweeps != cases[key]:
            raise ValueError("Source controls disagree")
        cases[key] = sweeps
    rows = {str(hz):{k:{str(h):label(spans, hz) for h, spans in v.items()}
                     for k, v in cases.items()} for hz in (50, 60, 100)}
    low = min(r["-100"]["duration_ms"] for r in rows["50"].values())
    high = max(r["100"]["duration_ms"] for r in rows["50"].values())
    return dict(schema="daedalus.cable_dwell.v1", mixed_sha256=MIXED, isolated_sha256=ISOLATED,
                rows=rows, min_period_exclusive_ms=high/4, max_period_inclusive_ms=low/5,
                scope="Five consecutive samples, ideal periodic clock, uniform phase, one closed "
                "interval per contacting trace. Keep continuous contact independent of dwell. "
                "Period band separates nominal heights on these traces only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
