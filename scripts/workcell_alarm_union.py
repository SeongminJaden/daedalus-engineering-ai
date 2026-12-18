"""Combine diagonal disagreement and worst-case independent reference decisions by target."""
import argparse
import json
from pathlib import Path

from scripts.workcell_diagonal_check import study as diagonal_study
from scripts.workcell_reference_disk import study as reference_study


def combine(diagonal, disk):
    targets = {r["target"] for r in diagonal}
    if len(targets) != len(diagonal):
        raise ValueError("Duplicate target")
    alarms = {r["target"] for r in diagonal if r["alarm"]}
    truth = {r["target"] for r in diagonal if r["either_blocked"]}
    output = []
    for record in disk:
        groups = [record[k] for k in ("always_clear", "always_blocked", "unresolved")]
        clear, blocked, unknown = map(set, groups)
        if clear | blocked | unknown != targets or sum(map(len, groups)) != len(targets):
            raise ValueError("Unmatched target partition")
        if alarms & clear:
            raise ValueError("Inconsistent diagonal and reference decisions")
        flagged = alarms | blocked
        output.append(dict(radius_um=record["radius_um"], diagonal_only=sorted(alarms-blocked),
                           reference_only=sorted(blocked-alarms), both=sorted(alarms & blocked),
                           flagged=len(flagged), certified_clear=sorted(clear),
                           unresolved=sorted(unknown-alarms), false_alarm=sorted(flagged-truth),
                           false_clear=sorted(clear & truth), blocked_unresolved=sorted(truth-flagged-clear)))
    return output


def study(visual, *, candidate=False):
    diagonal = diagonal_study(visual, candidate=candidate)
    disk = reference_study(visual, candidate=candidate)
    identity = {k:diagonal[k] for k in ("source_sha256", "visual_sha256", "collision_sha256",
                                       "diameter_mm", "matches_web_400")}
    if any(disk[k] != v for k,v in identity.items()):
        raise ValueError("Input mismatch")
    return dict(schema="daedalus.workcell_alarm_union.v1", **identity,
                source=combine(diagonal["source"]["rows"], disk["source"]),
                visual=combine(diagonal["visual"]["rows"], disk["visual"]),
                shared_shift=combine(diagonal["shared_shift_30um_x"]["rows"], disk["shared_shift"]),
                scope="Count each target once. Flag if diagonal predictions differ by over 40 micrometres "
                      "or the independent position check flags every admissible reading. Clearance requires "
                      "both predictions clear across the disk. Collision outcomes are used for scoring only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
