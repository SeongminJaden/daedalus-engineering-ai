"""Screen directed threshold-crossing delays from a local transition comparison."""
import argparse
import json
import math
from pathlib import Path


def bounds(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(x) not in (float, int) or not math.isfinite(x) for x in value)
            or value[0] > value[1]):
        raise ValueError("Expected finite ordered interval")
    return value


def screen(comparison, max_delay_s):
    if (type(max_delay_s) not in (float, int) or not math.isfinite(max_delay_s)
            or max_delay_s < 0):
        raise ValueError("Expected nonnegative finite delay cap")
    if comparison.get("schema") != "daedalus.workcell_transition_return.v1":
        raise ValueError("Unsupported comparison")
    rows, seen = [], set()
    for row in comparison["rows"]:
        window = row["directed_window_s"]
        if (not isinstance(window, list) or len(window) != 2 or
                any(type(x) not in (float, int) or not math.isfinite(x) for x in window)
                or window[0] == window[1]):
            raise ValueError("Invalid directed window")
        key = (row["node"], row["obstacle"], tuple(window))
        if key in seen:
            raise ValueError("Duplicate transition")
        seen.add(key)
        delay = None
        status = "unresolved"
        if (row["source_status"] == "bracketed_first_below"
                and row["candidate_status"] == "bracketed_first_below"):
            a, b = bounds(row["source_interval_s"]), bounds(row["candidate_interval_s"])
            if any(x < min(window) or x > max(window) for x in a+b):
                raise ValueError("Interval outside directed window")
            lo, hi = b[0]-a[1], b[1]-a[0]
            delay = [lo, hi] if window[1] > window[0] else [-hi, -lo]
            status = ("within_delay_cap" if delay[1] <= max_delay_s else
                      "exceeds_delay_cap" if delay[0] > max_delay_s else "uncertain")
        rows.append(dict(node=key[0], obstacle=key[1], directed_window_s=window,
                         directed_delay_interval_s=delay, status=status))
    if not rows:
        raise ValueError("Empty comparison")
    return dict(schema="daedalus.workcell_transition_delay_screen.v1",
                max_delay_s=max_delay_s, rows=rows,
                scope="Directed threshold timing only. Earlier crossings can have other "
                      "consequences. No contact or service provenance is established.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("comparison", type=Path)
    p.add_argument("--max-delay-s", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(screen(json.loads(args.comparison.read_bytes()), args.max_delay_s),
                     indent=2, allow_nan=False))
