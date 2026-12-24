"""Pair discrete FK positions by sample and report signed Cartesian design differences."""
import argparse
import json
import math

from .embodiment_joint_demo import SCHEMA, SPLITS, evaluate
from .embodiment_pilot import _digest

DESIGNS = {-.02: "short", 0.: "nominal", .02: "long"}
PAIRS = (("nominal", "short"), ("nominal", "long"), ("short", "long"))


def audit(receipt):
    if receipt["schema"] != "daedalus.joint_trajectory_replay.v1":
        raise ValueError("Unsupported source receipt")
    report = dict(schema="daedalus.joint_demo_endpoint_audit.v1",
                  replay_receipt_sha256=_digest(receipt), samples=[],
                  lineage={k: v for k, v in receipt.items() if k != "rows"})
    if receipt["status"] == "rejected_source" and not receipt["rows"]:
        return report
    if receipt["status"] != "evaluated" or not receipt["rows"]:
        raise ValueError("Expected a populated evaluated receipt")
    group = receipt["trajectory_group_id"]
    groups = {}
    designs = {}
    for row in receipt["rows"]:
        i = row["sample"]
        change = row["forearm_change_m"]
        pair = _digest([group, i])
        design = row["design_sha256"]
        if (change not in DESIGNS or row["pair_id"] != pair or row["row_id"] != _digest([pair, design])
                or designs.setdefault(change, design) != design):
            raise ValueError("Inconsistent pair or design identity")
        members = groups.setdefault(i, {})
        name = DESIGNS[change]
        if name in members:
            raise ValueError("Duplicate sample/design")
        members[name] = row
    if len(set(designs.values())) != 3 or designs.get(0.) != receipt["reference_design_sha256"]:
        raise ValueError("Missing or inconsistent reference and variant designs")
    commands = []
    for i in range(len(groups)):
        members = groups.get(i, {})
        if set(members) != set(DESIGNS.values()):
            raise ValueError("Missing sample or design")
        reference = members["nominal"]
        t, q = reference["time_s"], reference["q_rad"]
        commands.append((t, q))
        for row in members.values():
            if (t, q) != (row["time_s"], row["q_rad"]):
                raise ValueError("Mismatched sample time or joint command")
            p = row["tcp_position_m"]
            if row["status"] == "outside_joint_limits" and p is None and row["rejected_joints"]:
                continue
            if (row["status"] != "projected" or row["rejected_joints"] or not isinstance(p, list)
                    or len(p) != 3 or not all(math.isfinite(x) for x in p)):
                raise ValueError("Inconsistent FK endpoint status")
        differences = []
        for start, end in PAIRS:
            a, b = (members[key]["tcp_position_m"] for key in (start, end))
            delta = [y - x for x, y in zip(a, b)] if a is not None and b is not None else None
            differences.append(dict(from_design=start, to_design=end, delta_xyz_m=delta,
                                    distance_m=None if delta is None else math.hypot(*delta)))
        report["samples"].append(dict(sample=i, time_s=t, pair_id=reference["pair_id"],
                                      design_rows=members, comparisons=differences))
    if group != _digest([SCHEMA, designs[0.], receipt["joint_names"],
                         {"position": "rad", "time": "s"}, commands]):
        raise ValueError("Trajectory identity mismatch")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--expect-split", required=True, choices=SPLITS)
    args = parser.parse_args()
    receipt = evaluate(args.input, args.source_sha256, args.expect_split)
    print(json.dumps(audit(receipt), sort_keys=True, indent=2, allow_nan=False))
    return int(receipt["status"] != "evaluated")


if __name__ == "__main__":
    raise SystemExit(main())
