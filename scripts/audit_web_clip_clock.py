"""Compare pin motion in seconds and normalized phase for a shortened clip."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_interpolation import decode, value
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest


def span(rows):
    if any(row is None for row in rows.values()):
        raise ValueError("Unresolved pin correspondence")
    end = max(float(row[1][-1]) for row in rows.values())
    if not np.isfinite(end) or end <= 0:
        raise ValueError("Expected positive pin time span")
    return end


def error(a, am, b, bm, duration_a, duration_b, normalized):
    sa, sb = (duration_a, duration_b) if normalized else (1., 1.)
    end = 1. if normalized else duration_a
    times = sorted({0., end, *(float(t/sa) for t in a[1] if 0 < t/sa < end),
                    *(float(t/sb) for t in b[1] if 0 < t/sb < end)})
    return max(float(np.linalg.norm(value(a, am, t*sa, left)-value(b, bm, t*sb, left))*1000)
               for t in times for left in (False, True) if t > 0 or not left)


def compare(candidate):
    source, _ = build()
    a, am = decode(source)
    b, bm = decode(candidate)
    da, db = span(a), span(b)
    rows = {name: dict(seconds_error_mm=error(a[name], am.get(name, "LINEAR"), b[name],
                                             bm.get(name, "LINEAR"), da, db, False),
                       phase_error_mm=error(a[name], am.get(name, "LINEAR"), b[name],
                                           bm.get(name, "LINEAR"), da, db, True))
            for name in TRACKS}
    return dict(schema="daedalus.web_pin_clock.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), source_span_s=da, supplied_span_s=db,
                tracks=rows, scope="Span is the last registered pin key, not necessarily player duration. "
                "Seconds comparison holds endpoints after the last key. Looping is unassessed.")


def shortened(source):
    doc, data = parse(source)
    clip, = doc["animations"]
    inputs = {s["input"] for s in clip["samplers"]}
    index, = inputs
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    if (acc["componentType"] != 5126 or acc["type"] != "SCALAR" or view["buffer"] != 0
            or "byteStride" in view or "sparse" in acc):
        raise ValueError("Unsupported time accessor")
    offset = view.get("byteOffset", 0)+acc.get("byteOffset", 0)
    times = np.frombuffer(data, dtype="<f4", count=acc["count"], offset=offset).copy()*.5
    data = bytearray(data)
    data[offset:offset+times.nbytes] = times.tobytes()
    acc["min"], acc["max"] = [float(times.min())], [float(times.max())]
    return encode(doc, bytes(data))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = build()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identity=compare(source), half_duration=compare(shortened(source)))
    print(json.dumps(result, indent=2, allow_nan=False))
