"""Conservative label bounds for a clock with bounded sample displacement."""
import json
from math import floor, isfinite

from scripts.workcell_cable_dwell import archive

PARENT = "7e3370a6981b026ad483f9711b48fcd376f0fe8f1edd3b1cab0011d4a177653c"
SPAN_MS = 65.


def bounds(duration, hz, jitter):
    if not all(map(isfinite, (duration, hz, jitter))) or duration < 0 or hz <= 0:
        raise ValueError("Invalid interval or rate")
    period = 1000/hz
    if not 0 <= 2*jitter < period:
        raise ValueError("Clock must preserve sample order")
    # Nominal ticks in the eroded interval always hit. Only ticks in the
    # expanded interval can hit. Zero duration denotes an empty source trace.
    low = max(0, floor((duration-2*jitter)/period))
    high = floor((duration+2*jitter)/period)+1 if duration else 0
    shortest = max(0., (low-1)*period-2*jitter)
    longest = min(duration, (high-1)*period+2*jitter) if high else 0.

    def classify(a, b, limit):
        return "always" if a >= limit else "never" if b < limit else "unresolved"

    return dict(contact=duration > 0, duration_ms=duration, hit_bounds=[low, high],
                span_bounds_ms=[shortest, longest], five_hits=classify(low, high, 5),
                span=classify(shortest, longest, SPAN_MS))


def study():
    source = archive("workcell-web-cable-dwell.json", PARENT)["rows"]["50"]
    rows = []
    for hz in (50, 60, 100):
        for jitter in (0., .5):
            cases = {name:{h:bounds(r["duration_ms"], hz, jitter) for h, r in group.items()}
                     for name, group in source.items()}
            rows.append(dict(hz=hz, jitter_ms=jitter, cases=cases))
    duration = source["job_617"]["-100"]["duration_ms"]
    # Center six nominal samples around the closed interval, then move the
    # first and last outward. The other four timestamps are unchanged.
    nominal = [duration/2+(i-2.5)*1000/60 for i in range(6)]
    shifted = [nominal[0]-.5, *nominal[1:-1], nominal[-1]+.5]
    return dict(schema="daedalus.cable_jitter.v1", parent_sha256=PARENT,
                span_threshold_ms=SPAN_MS, rows=rows,
                witness_617_ms=dict(duration=duration, nominal=nominal, shifted=shifted),
                scope="Independent bounded timestamp displacement, no dropped ticks. "
                "Span uses actual first and last hit times. Offline label comparison only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
