"""Minimum common output-torque rating for ordered prefixes of frozen held-out poses."""
import json
import math

from .embodiment_transfer_fixture import load

SOURCE = ("embodiment-heldout-holding-torque-v1.json",
          "cb81d5664947d17fe4a9cd0740a3c4b523571b37ac4a0e6d97fc920825bab7fc")


def prefixes(rows, joint_names):
    peak, witnesses, blocker = 0., [], None
    result = []
    for i, row in enumerate(rows):
        if row["sample"] != i:
            raise ValueError("Expected contiguous chronological goal indices")
        holding = row["holding"]
        if holding is None and blocker is None:
            blocker = dict(sample=i, status=row["ik_status"])
        if blocker is None:
            torques = holding["loaded_nm"]
            if len(torques) != len(joint_names) or not all(map(math.isfinite, torques)):
                raise ValueError("Incomplete joint loading")
            for joint, torque in zip(joint_names, torques):
                if abs(torque) > peak:
                    peak, witnesses = abs(torque), []
                if abs(torque) == peak:
                    witnesses.append(dict(sample=i, joint=joint, signed_nm=torque, pose_sha256=row["pose_sha256"]))
        result.append(dict(sites=i+1, minimum_rating_nm=peak if blocker is None else None,
                           witnesses=witnesses.copy() if blocker is None else [], first_unassessed=blocker))
    return result


def study():
    parent = load(*SOURCE)
    if len(set(parent["output_limits_nm"])) != 1:
        raise ValueError("Parent screen used unequal joint limits")
    cases = []
    for c in parent["cases"]:
        policies = {p:prefixes([r for r in c["rows"] if r["policy"] == p],c["joint_names"])
                    for p in ("teacher","clone")}
        common = []
        for a,b in zip(policies["teacher"],policies["clone"],strict=True):
            ratings = [a["minimum_rating_nm"],b["minimum_rating_nm"]]
            common.append(max(ratings) if None not in ratings else None)
        cases.append(dict(design_sha256=c["design_sha256"],length_m=c["length_m"],wall_mm=c["wall_mm"],
                          policies=policies,minimum_rating_for_both_nm=common))
    return dict(schema="daedalus.heldout_prefix_budget.v1", parent_sha256=SOURCE[1], split=parent["split"],
                trajectory_group_id=parent["trajectory_group_id"],payload_kg=parent["payload_kg"],
                parent_output_limits_nm=parent["output_limits_nm"], cases=cases,
                scope="Exploratory static gravity on frozen, previously assessed poses in goal order. "
                      "Minimum symmetric common torque rating across six joints. First unavailable IK pose blocks "
                      "every longer prefix. Alternate poses, inter-goal loads, actuator selection and tracking unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
