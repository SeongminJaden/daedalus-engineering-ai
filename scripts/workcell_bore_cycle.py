"""Worst first-flag delay in a cyclic four-probe workcell inspection."""
import argparse
from hashlib import sha256
import json
from math import gcd

from scripts import workcell_bore_inspection as inspection

PARENT = "f09885a928638e3c42ccf568295fc58c2291988d4efe987b0bd586fd4f2a7bc4"


def cycle(offsets, stride):
    if len(offsets) != 4 or any(type(i) is not int or not 0 <= i < 9 for i in offsets):
        raise ValueError("Expected four column offsets")
    if type(stride) is not int or gcd(stride, 9) != 1:
        raise ValueError("Schedule omits columns")
    return [[f"bushing-{i}-{(j + t*stride) % 9}" for i, j in enumerate(offsets)] for t in range(9)]


def delay(frames, blocked):
    """An adversary drops the first positive frame. Count from one."""
    if not set(blocked) <= inspection.entry.ROSTER:
        raise ValueError("Unknown bushing")
    flagged = [i for i, frame in enumerate(frames) if set(frame).intersection(blocked)]
    if not flagged:
        return dict(flagged_frames=[], intact=None, one_loss=None)
    trials = []
    for start in range(9):
        hits = sorted((i-start) % 9 + 1 for i in flagged)
        trials.append((hits[0], (hits + [hits[0]+9])[1]))
    return dict(flagged_frames=flagged, intact=max(t[0] for t in trials), one_loss=max(t[1] for t in trials))


def report(candidate=None):
    raw = (inspection.entry.ROOT / "workcell-web-400-inspection.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected inspection archive")
    source = json.loads(raw) if candidate is None else inspection.report(candidate)
    schedules = {"aligned": cycle([0]*4, 1), "staggered": cycle([0, 2, 4, 6], 1),
                 "stride_two": cycle([0, 2, 4, 6], 2)}
    rows = [dict(radius_reduction_um=r["radius_reduction_um"], blocked=len(r["blocked"]),
                 delays={name: delay(frames, r["blocked"]) for name, frames in schedules.items()})
            for r in source["cases"]]
    return dict(schema="daedalus.bore_cycle.v1", visual_sha256=source["visual_sha256"],
                collision_sha256=source["collision_sha256"], archive_sha256=PARENT if candidate is None else None,
                schedules=schedules, rows=rows, scope="Stationary mid-bore labels, any cyclic start, "
                "one-based frames to first flag. At most one entire frame erased over two cycles. "
                "Null denotes no blocked site. No motion timing or stopping model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", nargs=2, metavar=("GLB", "SHA256"))
    print(json.dumps(report(parser.parse_args().candidate), indent=2, allow_nan=False))
