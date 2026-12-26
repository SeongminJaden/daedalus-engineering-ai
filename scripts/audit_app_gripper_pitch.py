"""Screen workpiece pitch against sampled jaw height engagement."""
import json
import math

from scripts import app_gripper_aperture as aperture
from scripts import app_gripper_engagement as engagement
from scripts import export_app_gripper_refinement as export
from scripts.screen_app_gripper_workpiece import HEIGHT_MM, MIN_ENGAGEMENT_MM

PIVOT_Y_M = .075


def screen(sections, pitch_deg):
    if not math.isfinite(pitch_deg) or abs(pitch_deg) > 15 or not sections:
        raise ValueError("Expected sections and finite pitch within 15 degrees")
    theta = math.radians(pitch_deg)
    half = HEIGHT_MM / (2000 * math.cos(theta))
    rows = []
    for section in sections:
        center = math.tan(theta) * (section["y_m"] - PIVOT_Y_M)
        overlaps = [max(0., min(hi, center + half) - max(lo, center - half))*1000
                    for lo, hi in section["jaw_z_spans_m"]]
        if len(overlaps) != 2:
            raise ValueError("Expected two jaw spans")
        rows.append(dict(y_m=section["y_m"], center_z_mm=center*1000, overlap_mm=overlaps))
    minimum = min(min(r["overlap_mm"]) for r in rows)
    return dict(pitch_deg=pitch_deg, minimum_overlap_mm=minimum,
                engagement_pass=minimum >= MIN_ENGAGEMENT_MM, rows=rows)


def audit():
    blob, manifest = export.candidate()
    sections = engagement.sections(blob)
    return dict(schema="daedalus.app_gripper_pitch_control.v1",
                source_sha256=manifest["glb_sha256"], pivot_y_m=PIVOT_Y_M,
                height_mm=HEIGHT_MM, minimum_engagement_mm=MIN_ENGAGEMENT_MM,
                cases={str(p): screen(sections, p) for p in (0., -15., 15.)},
                scope="Rigid projected slab at sampled jaw sections. No finite workpiece ends, "
                      "contact forces, insertion path or APP result are measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
