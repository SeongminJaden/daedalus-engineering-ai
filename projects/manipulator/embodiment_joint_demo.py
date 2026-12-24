"""Read authorized joint-position commands and pair their FK projections by sample."""
import argparse
import hashlib
import json
from pathlib import Path

from core.assembly import forward_kinematics
from .arm import build_arm
from .embodiment_demo import _finite, _unique_fields
from .embodiment_pilot import _digest
from .startup_torque import _changed_forearm_length

SCHEMA = "daedalus.joint_trajectory_demo.v1"
SPLITS = ("development", "held_out", "negative_control")
FIELDS = {"schema", "demo_id", "split", "units", "joint_names", "reference_design_sha256",
          "provenance", "permitted_use", "samples", "content_sha256"}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _validated_samples(doc, expected_split, names, design_hash):
    if not isinstance(doc, dict) or set(doc) != FIELDS or doc["schema"] != SCHEMA:
        raise ValueError("Invalid joint-trajectory schema or fields")
    if doc["content_sha256"] != _digest({k: v for k, v in doc.items() if k != "content_sha256"}):
        raise ValueError("Content hash mismatch")
    if expected_split not in SPLITS or doc["split"] != expected_split:
        raise ValueError("Whole-trajectory split mismatch")
    provenance = doc["provenance"]
    if (not _text(doc["demo_id"]) or not isinstance(provenance, dict)
            or set(provenance) != {"creator", "kind", "source", "permission_basis"}
            or not all(map(_text, provenance.values()))):
        raise ValueError("Missing demonstration identity or provenance")
    uses = doc["permitted_use"]
    if not isinstance(uses, list) or not all(map(_text, uses)) or "paired_kinematic_replay" not in uses:
        raise ValueError("Missing permission for paired kinematic replay")
    if doc["reference_design_sha256"] != design_hash or doc["units"] != {"position": "rad", "time": "s"}:
        raise ValueError("Reference design or units mismatch")
    columns = doc["joint_names"]
    if (not isinstance(columns, list) or not all(map(_text, columns))
            or len(columns) != 6 or set(columns) != set(names)):
        raise ValueError("Expected six distinct reference joint names")
    indices = [columns.index(name) for name in names]
    if not isinstance(doc["samples"], list) or not 1 <= len(doc["samples"]) <= 1000:
        raise ValueError("Expected 1 to 1000 ordered samples")
    samples = []
    previous = -1.
    for i, sample in enumerate(doc["samples"]):
        if not isinstance(sample, dict) or set(sample) != {"t", "q"}:
            raise ValueError(f"Invalid sample fields at index {i}")
        t, q = sample["t"], sample["q"]
        if not _finite(t) or t < 0 or t <= previous:
            raise ValueError(f"Invalid or unordered timestamp at index {i}")
        if not isinstance(q, list) or len(q) != 6 or not all(map(_finite, q)):
            raise ValueError(f"Invalid joint positions at index {i}")
        samples.append((float(t), [float(q[j]) + 0.0 for j in indices]))
        previous = t
    return samples


def evaluate(path, source_sha256, expected_split):
    """Verify the caller's independent file pin before evaluating any sample."""
    raw = Path(path).read_bytes()
    source = hashlib.sha256(raw).hexdigest()
    receipt = dict(schema="daedalus.joint_trajectory_replay.v1", source_sha256=source,
                   expected_source_sha256=source_sha256, expected_split=expected_split, rows=[])
    arm = build_arm()
    design_hash = _digest(arm.model_dump(mode="json"))
    names = [joint.name for joint in arm.actuated_joints()]
    try:
        if source != source_sha256:
            raise ValueError("Source file hash mismatch")
        doc = json.loads(raw, object_pairs_hook=_unique_fields)
        samples = _validated_samples(doc, expected_split, names, design_hash)
    except (ValueError, OverflowError, RecursionError) as error:
        return dict(receipt, status="rejected_source", reason=str(error))
    group = _digest([SCHEMA, design_hash, names, doc["units"], samples])
    receipt.update(status="evaluated", split=doc["split"], demo_id=doc["demo_id"],
                   provenance=doc["provenance"], permitted_use=doc["permitted_use"],
                   content_sha256=doc["content_sha256"], trajectory_group_id=group,
                   reference_design_sha256=design_hash, joint_names=names, frame="arm_base")
    for change in (-.02, 0., .02):
        design = _changed_forearm_length(arm, change)
        design_id = _digest(design.model_dump(mode="json"))
        for i, (t, q) in enumerate(samples):
            invalid = [j.name for j, value in zip(design.actuated_joints(), q)
                       if not j.within_limits(value, tol=0.)]
            pair = _digest([group, i])
            receipt["rows"].append(dict(row_id=_digest([pair, design_id]), pair_id=pair,
                sample=i, time_s=t, q_rad=q, forearm_change_m=change, design_sha256=design_id,
                status="outside_joint_limits" if invalid else "projected", rejected_joints=invalid,
                tcp_position_m=None if invalid else forward_kinematics(design, q).tool_position().tolist()))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--expect-split", choices=SPLITS, required=True)
    args = parser.parse_args()
    result = evaluate(args.input, args.source_sha256, args.expect_split)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return int(result["status"] == "rejected_source")


if __name__ == "__main__":
    raise SystemExit(main())
