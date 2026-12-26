"""Compare coupled pose screens of one local APP return with the selected gripper."""
import argparse
import itertools
import json
from pathlib import Path

from scripts import app_gripper_aperture as aperture
from scripts import app_gripper_engagement as engagement
from scripts import audit_app_gripper_candidate as candidate
from scripts import audit_app_gripper_combined_pose as pose
from scripts import export_app_gripper_refinement as export

POSES = tuple(itertools.product((-.05, 0., .05), (-14.7, 0., 14.7)))


def measurements(blob):
    gaps, heights = aperture.apertures(blob), engagement.sections(blob)
    result = {}
    for yaw, pitch in POSES:
        row = pose.screen(gaps, heights, yaw, pitch)
        result[f"{yaw},{pitch}"] = {k: row[k] for k in ("minimum_gap_mm", "minimum_overlap_mm", "passes")}
    return result


def audit(supplied=None):
    reference, manifest = export.candidate()
    supplied = reference if supplied is None else supplied
    if len(supplied) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size budget")
    base = measurements(reference)
    try:
        actual = measurements(supplied)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(schema="daedalus.app_gripper_pose_return.v1", status="unresolved",
                    reference_sha256=manifest["glb_sha256"], supplied_sha256=aperture.digest(supplied),
                    reason=str(exc))
    rows = {k: dict(reference=base[k], supplied=actual[k]) for k in base}
    return dict(schema="daedalus.app_gripper_pose_return.v1", status="measured",
                reference_sha256=manifest["glb_sha256"], supplied_sha256=aperture.digest(supplied),
                lost_poses=[k for k in base if base[k]["passes"] and not actual[k]["passes"]],
                rows=rows, scope="Sampled rigid slab projection in the registered frame. "
                                "No contact mechanics, finite ends or APP execution is established.")


def controls():
    reference, _ = export.candidate()
    return dict(schema="daedalus.app_gripper_pose_return_controls.v1",
                identity=audit(reference), inward_jaw=audit(candidate.inward_jaw(reference)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
