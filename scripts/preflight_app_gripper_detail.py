"""Verify a selected local gripper before any separately authorized APP run."""
import argparse
import json

from scripts import choose_app_gripper_detail as choose


def audit():
    decision = choose.audit()
    level = decision["selected_level"]
    if level is None:
        raise ValueError("No eligible gripper")
    selected, = [r for r in decision["options"] if r["level"] == level]
    blob = choose.variant(level)
    if choose.aperture.digest(blob) != selected["sha256"]:
        raise ValueError("Selected gripper changed")
    pose = choose.pose.audit(blob)
    if pose["status"] != "measured":
        raise ValueError("Pose return unresolved")
    return dict(schema="daedalus.app_gripper_detail_preflight.v1",
                reference_sha256=decision["reference_sha256"], selected=selected,
                pose_count=len(pose["rows"]), lost_poses=pose["lost_poses"],
                local_screen_pass=not pose["lost_poses"] and selected["eligible"],
                app_entitlement_verified=False, device_eligibility_verified=False,
                live_credit_quote=None, app_result=None,
                scope="Local preflight only. Entitlement, cloud authorization and live quote require independent verification.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(), indent=2, allow_nan=False))
