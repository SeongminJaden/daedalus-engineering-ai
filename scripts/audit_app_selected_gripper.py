"""Assess one local APP return against the selected gripper's functional screens."""
import argparse
import json
from pathlib import Path

from scripts import audit_app_gripper_candidate as shape
from scripts import audit_app_gripper_pose_return as pose
from scripts import choose_app_gripper_detail as choose


def reference():
    decision = choose.audit()
    level = decision["selected_level"]
    if level is None:
        raise ValueError("No selected gripper")
    row, = [r for r in decision["options"] if r["level"] == level]
    blob = choose.variant(level)
    if choose.aperture.digest(blob) != row["sha256"]:
        raise ValueError("Selected gripper changed")
    return blob


def audit(blob):
    selected = reference()
    geometry = shape.audit(blob)
    poses = pose.audit(blob)
    reasons = []
    if geometry["missing_nodes"] or geometry["added_nodes"] or geometry["changed_invariants"]:
        reasons.append("topology")
    if any(x != "within_screen" for x in geometry["functional"].values()):
        reasons.append("functional_geometry")
    if not geometry["insertion_margin_pass"]:
        reasons.append("insertion_margin")
    if poses["status"] != "measured":
        reasons.append("pose_unresolved")
    elif poses["lost_poses"]:
        reasons.append("pose")
    return dict(schema="daedalus.app_selected_gripper_audit.v1",
                selected_sha256=choose.aperture.digest(selected),
                supplied_sha256=choose.aperture.digest(blob), status="review" if reasons else "within_screen",
                reasons=reasons, supplied_faces=geometry["supplied_faces"],
                minimum_sampled_clearance_mm=geometry["minimum_sampled_clearance_mm"],
                pose_status=poses["status"], lost_poses=poses.get("lost_poses"),
                scope="Local geometry screen against the refined source and registered pose grid. "
                      "No APP execution, force or contact validation is established.")


def controls():
    blob = reference()
    return dict(schema="daedalus.app_selected_gripper_controls.v1",
                identity=audit(blob), inward_jaw=audit(shape.inward_jaw(blob)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
