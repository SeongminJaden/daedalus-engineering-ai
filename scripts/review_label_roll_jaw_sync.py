"""Measure relative jaw centering over a supplied label-roll motion GLB."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_label_roll_motion import TRACKS, build, sha

LEFT, RIGHT, SPOOL = "label-roll-jaw-left", "label-roll-jaw-right", "label-roll-spool"
# Illustrative inspection threshold, not a gripper specification.
LIMIT_MM = 1.0


def delayed_right_control(source):
    """Delay right opening by one source interval, retaining terminal pose and Y."""
    doc, data = parse(source)
    clip = doc["animations"][0]
    channel, = [c for c in clip["channels"] if
                doc["nodes"][c["target"]["node"]]["name"] == RIGHT]
    sampler = clip["samplers"][channel["sampler"]]
    accessor = doc["accessors"][sampler["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    values = np.frombuffer(data, dtype="<f4", count=accessor["count"]*3, offset=start).reshape(-1, 3).copy()
    values[1:, 0] = np.concatenate(([values[0, 0]], values[1:-1, 0]))
    # Preserve the final opening, so both end poses still match.
    values[-1, 0] = np.float32(TRACKS[RIGHT][-1][0])
    changed = bytearray(data)
    changed[start:start+values.nbytes] = values.tobytes()
    accessor["min"], accessor["max"] = values.min(axis=0).tolist(), values.max(axis=0).tolist()
    return encode(doc, bytes(changed))


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    result = dict(schema="daedalus.label_roll_jaw_sync.v1", source_sha256=sha(source),
                  candidate_sha256=sha(candidate), threshold_mm=LIMIT_MM,
                  service_provenance_verified=False,
                  scope="Relative X offsets of the two jaw roots and spool, over source seconds 0–2. "
                        "The threshold is illustrative. No contact, force or physical centering is measured.")
    if contract(candidate) != "within_contract":
        return dict(result, status="unresolved", reason="changed_channel_contract")
    try:
        ref, got = tracks(source, TRACKS), tracks(candidate, TRACKS)
        for name in (LEFT, RIGHT, SPOOL):
            if ref[name] is None or got[name] is None or ref[name][0] != "linear" or got[name][0] != "linear":
                return dict(result, status="unresolved", reason="missing_linear_root_correspondence")
        times = sorted({0., 2., *(float(t) for rows in (ref, got) for r in rows.values()
                                 for t in r[1] if 0 <= t <= 2)})

        def center(rows):
            def x(name):
                r = rows[name]
                return np.interp(times, r[1], r[2][:, 0])
            return ((x(LEFT)+x(RIGHT))/2-x(SPOOL))*1000

        baseline, actual = center(ref), center(got)
        error = actual-baseline
        worst = int(np.argmax(np.abs(error)))
        # A piecewise-linear signal exceeds the threshold on analytically clipped intervals.
        duration = 0.
        for t0, t1, a, b in zip(times, times[1:], error, error[1:]):
            cuts = [0., 1.]
            if b != a:
                cuts += [float((limit-a)/(b-a)) for limit in (-LIMIT_MM, LIMIT_MM)
                         if 0 < (limit-a)/(b-a) < 1]
            cuts.sort()
            duration += (t1-t0)*sum(v-u for u,v in zip(cuts,cuts[1:])
                                    if abs(a+(b-a)*(u+v)/2) > LIMIT_MM)
        return dict(result, status="compared", max_error_mm=float(abs(error[worst])),
                    signed_error_mm=float(error[worst]), worst_time_s=times[worst],
                    seconds_over_threshold=float(duration),
                    samples=[dict(time_s=t, source_center_mm=float(s), candidate_center_mm=float(c),
                                  error_mm=float(e)) for t,s,c,e in zip(times,baseline,actual,error)])
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc))


def controls():
    source, _ = build()
    return dict(schema="daedalus.label_roll_jaw_sync_controls.v1", synthetic=True,
                identity=compare(source), delayed_right=compare(delayed_right_control(source)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--controls", action="store_true")
    group.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if args.controls else compare(args.candidate.read_bytes()),
                     indent=2, allow_nan=False))
