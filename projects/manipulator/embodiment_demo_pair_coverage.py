"""Check complete, one-to-one static design/site pairs in v1 synthetic evaluation JSONL."""
import argparse
import hashlib
import json
from pathlib import Path

from .embodiment_demo_split_audit import DEMO, POLICY, check_row
from .embodiment_policy import SEED, _changed_forearm_length, _digest, _unique_fields, build_arm, load_demo, load_policy


def coverage(demo_path, policy_path, direct_path, output_path):
    demo, demo_file = load_demo(demo_path)
    policy, policy_file = load_policy(policy_path)
    group = _digest([demo["frame"], demo["units"], demo["samples"]])
    arm = build_arm()
    designs = {_digest(_changed_forearm_length(arm, delta).model_dump(mode="json")): delta
               for delta in (-.02, 0., .02)}
    expected = {(design, i) for design in designs for i in range(len(demo["samples"]))}
    evaluations, hashes = [], {}
    for schema, path in ((DEMO, direct_path), (POLICY, output_path)):
        raw = Path(path).read_bytes()
        hashes[schema] = hashlib.sha256(raw).hexdigest()
        seen = {}
        for line in raw.splitlines():
            row = json.loads(line, object_pairs_hook=_unique_fields)
            check_row(row, {demo_file: (group, demo)}, {group: {"split": demo["split"]}})
            design, i = key = (row["design_sha256"], row["sample"])
            if key in seen or key not in expected or row["schema"] != schema:
                raise ValueError(f"Duplicate, unexpected or misplaced evaluation {key}")
            sample = demo["samples"][i]
            if schema == DEMO:
                ids = ["demo_eval.v1"]
                target, seed = row["target_m"], row["initial_q_rad"]
            else:
                ids = ["policy_eval.v1", policy["content_sha256"]]
                target, seed = row["observation"][1], row["seed_q_rad"]
                if (row["policy_file_sha256"], row["policy_sha256"]) != (policy_file, policy["content_sha256"]):
                    raise ValueError("Frozen fixture identity mismatch")
            if (row["row_id"] != _digest([*ids, demo["content_sha256"], design, i]) or
                    row["forearm_change_m"] != designs[design] or row["time_s"] != sample["t"] or
                    target != sample["xyz"] or seed != list(SEED) or row["permitted_use"] != demo["permitted_use"] or
                    row["assumed_density_kg_m3"] != 2700. or row["payload_kg"] != 0. or
                    row["joint_names"] != [j.name for j in arm.actuated_joints()] or type(row["success"]) != bool):
                raise ValueError(f"Evaluation identity or paired controls differ for {key}")
            seen[key] = row
        if expected != seen.keys():
            raise ValueError(f"Missing evaluation cells: {sorted(expected - seen.keys())}")
        evaluations.append(seen)
    direct, fixture = evaluations
    return dict(schema="daedalus.demo_pair_coverage.v1", demo_id=demo["demo_id"], split=demo["split"],
                trajectory_group_id=group, demo_file_sha256=demo_file, policy_file_sha256=policy_file,
                evaluation_file_sha256=hashes, independent_trajectories=1,
                pairs=[dict(design_sha256=d, forearm_change_m=designs[d], sample=i,
                            direct_row_id=direct[d,i]["row_id"], fixture_row_id=fixture[d,i]["row_id"],
                            direct_success=direct[d,i]["success"], fixture_success=fixture[d,i]["success"])
                       for d in designs for i in range(len(demo["samples"]))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("demo", "policy", "direct_evaluations", "policy_evaluations"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(coverage(args.demo, args.policy, args.direct_evaluations, args.policy_evaluations), indent=2))
