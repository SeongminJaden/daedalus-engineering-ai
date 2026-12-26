"""Screen coupled workpiece yaw and pitch at sampled jaw sections."""
import itertools
import json
import math

import numpy as np

from scripts import app_gripper_aperture as aperture
from scripts import app_gripper_engagement as engagement
from scripts import export_app_gripper_refinement as export
from scripts.audit_app_gripper_yaw import PIVOT_Y_M, WIDTH_MM
from scripts.choose_app_gripper_opening import MIN_CLEARANCE_MM
from scripts.screen_app_gripper_workpiece import HEIGHT_MM, MIN_ENGAGEMENT_MM


def clip_z(polygon, level, above):
    if not polygon:
        return []
    output = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        inside_a = a[1] >= level if above else a[1] <= level
        inside_b = b[1] >= level if above else b[1] <= level
        if inside_a:
            output.append(a)
        if inside_a != inside_b:
            output.append(a + (b-a) * ((level-a[1])/(b[1]-a[1])))
    return output


def section_polygon(y, yaw_deg, pitch_deg):
    if not all(math.isfinite(v) for v in (y, yaw_deg, pitch_deg)) or abs(yaw_deg) > 1 or abs(pitch_deg) > 15:
        raise ValueError("Outside registered pose range")
    yaw, pitch = map(math.radians, (yaw_deg, pitch_deg))
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    # R = Rz(yaw) Rx(pitch). Local x and z coordinates define an infinite slab.
    matrix = np.array([[cy, 0], [sy*sp, cp]])
    dy = y-PIVOT_Y_M
    return [np.linalg.solve(matrix, [x-sy*dy, z+cy*sp*dy])
            for x, z in ((-WIDTH_MM/2000, -HEIGHT_MM/2000), (WIDTH_MM/2000, -HEIGHT_MM/2000),
                         (WIDTH_MM/2000, HEIGHT_MM/2000), (-WIDTH_MM/2000, HEIGHT_MM/2000))]


def screen(gaps, heights, yaw_deg, pitch_deg):
    rows = []
    for gap, height in zip(gaps, heights, strict=True):
        if gap["y_m"] != height["y_m"]:
            raise ValueError("Section correspondence mismatch")
        spans = gap["intervals_x_m"]
        if any(lo <= 0 <= hi for lo, hi in spans):
            raise ValueError("Crossed jaw midplane")
        left = max(hi for lo, hi in spans if hi < 0)
        right = min(lo for lo, hi in spans if lo > 0)
        polygon = section_polygon(gap["y_m"], yaw_deg, pitch_deg)
        jaws = []
        for side, (lo, hi) in enumerate(height["jaw_z_spans_m"]):
            clipped = clip_z(clip_z(polygon, lo, True), hi, False)
            if not clipped:
                jaws.append(dict(gap_mm=None, overlap_mm=0.))
                continue
            x = [p[0] for p in clipped]
            z = [p[1] for p in clipped]
            clearance = min(x)-left if side == 0 else right-max(x)
            jaws.append(dict(gap_mm=float(clearance*1000), overlap_mm=float((max(z)-min(z))*1000)))
        rows.append(dict(y_m=gap["y_m"], jaws=jaws))
    if not rows:
        raise ValueError("Empty section roster")
    measured = [j["gap_mm"] for row in rows for j in row["jaws"] if j["gap_mm"] is not None]
    minimum = min(measured) if measured else None
    overlap = min(j["overlap_mm"] for row in rows for j in row["jaws"])
    return dict(yaw_deg=yaw_deg, pitch_deg=pitch_deg, minimum_gap_mm=minimum,
                minimum_overlap_mm=overlap, passes=minimum is not None and minimum >= MIN_CLEARANCE_MM
                and overlap >= MIN_ENGAGEMENT_MM, rows=rows)


def audit():
    blob, manifest = export.candidate()
    gaps, heights = aperture.apertures(blob), engagement.sections(blob)
    cases = {f"{y},{p}": screen(gaps, heights, y, p)
             for y, p in itertools.product((-.05, 0., .05), (-14.7, 0., 14.7))}
    return dict(schema="daedalus.app_gripper_combined_pose.v1", source_sha256=manifest["glb_sha256"],
                rotation_order="Rz(yaw) Rx(pitch)", cases=cases,
                scope="Infinite rigid rectangular slab, clipped to sampled jaw height spans. "
                      "Horizontal clearance is a projected bound within each jaw's height span. "
                      "No finite ends, force, continuous insertion or APP output is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
