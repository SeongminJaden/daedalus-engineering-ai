"""Estimate independent yaw and pitch limits for the selected rigid gripper input."""
import json

from scripts import app_gripper_aperture as aperture
from scripts import app_gripper_engagement as engagement
from scripts import audit_app_gripper_pitch as pitch
from scripts import audit_app_gripper_yaw as yaw
from scripts import export_app_gripper_refinement as export


def boundary(score, limit, max_angle):
    """Refine the first sampled pass-to-fail interval."""
    grid = [score(max_angle * i / 16) - limit for i in range(17)]
    if grid[0] < 0:
        return dict(passing_deg=None, failing_deg=0.)
    crossing = next((i for i in range(1, 17) if grid[i] < 0), None)
    if crossing is None:
        return dict(passing_deg=max_angle, failing_deg=None)
    lo, hi = max_angle * (crossing - 1) / 16, max_angle * crossing / 16
    local = [score(lo + (hi-lo)*i/16) for i in range(17)]
    if any(b > a + 1e-8 for a, b in zip(local, local[1:])):
        raise ValueError("Crossing interval is not monotone on the refinement grid")
    for _ in range(32):
        mid = (lo + hi) / 2
        if score(mid) >= limit:
            lo = mid
        else:
            hi = mid
    return dict(passing_deg=lo, failing_deg=hi)


def audit():
    blob, manifest = export.candidate()
    gaps, heights = aperture.apertures(blob), engagement.sections(blob)
    rows = {}
    for sign in (-1, 1):
        y = boundary(lambda a: yaw.screen(gaps, sign*a)["minimum_gap_mm"], yaw.MIN_CLEARANCE_MM, 1.)
        p = boundary(lambda a: pitch.screen(heights, sign*a)["minimum_overlap_mm"],
                     pitch.MIN_ENGAGEMENT_MM, 15.)
        rows[str(sign)] = dict(yaw=y, pitch=p)
    return dict(schema="daedalus.app_gripper_pose_envelope.v1", source_sha256=manifest["glb_sha256"],
                limits=rows, scope="Independent single-axis rigid slab screens at sampled jaw planes. "
                "First sampled failure on 17 points per direction is refined after a local monotonicity check. No continuous guarantee. "
                "Combined rotations, finite ends, contact and APP results are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
