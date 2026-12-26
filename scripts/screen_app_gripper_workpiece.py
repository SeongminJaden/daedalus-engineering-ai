"""Screen a rigid rectangular workpiece against sampled gripper sections."""
import json

from scripts import app_gripper_aperture as aperture
from scripts import app_gripper_engagement as engagement

# Illustrative workpiece dimensions, not a measured part specification.
WIDTH_MM = (37.5, 38.5)
HEIGHT_MM = 12.
MIN_ENGAGEMENT_MM = 2.


def screen(blob):
    gaps, sections = aperture.apertures(blob), engagement.sections(blob)
    rows = []
    half = HEIGHT_MM / 2000
    for gap, section in zip(gaps, sections, strict=True):
        if gap["y_m"] != section["y_m"]:
            raise ValueError("Section correspondence mismatch")
        overlaps = [max(0., min(hi, half)-max(lo, -half))*1000
                    for lo, hi in section["jaw_z_spans_m"]]
        width = gap["gap_mm"]
        worst = None if width is None else width-WIDTH_MM[1]
        rows.append(dict(y_m=gap["y_m"], gap_mm=width, worst_width_clearance_mm=worst,
                         jaw_height_overlap_mm=overlaps,
                         clearance_pass=None if worst is None else worst >= 0,
                         engagement_pass=min(overlaps) >= MIN_ENGAGEMENT_MM))
    return dict(sha256=aperture.digest(blob), sections=rows,
                all_sampled_clearance_pass=all(r["clearance_pass"] is True for r in rows),
                all_sampled_engagement_pass=all(r["engagement_pass"] for r in rows))


def controls():
    source = aperture.fixture()
    cases = dict(identity=source, closed=aperture.fixture(close_m=.0005),
                 lifted=engagement.lifted_jaw(source), missing_tooth=aperture.fixture(omit_left_tooth=2))
    return dict(schema="daedalus.app_gripper_workpiece.v1", source_sha256=aperture.digest(source),
                workpiece=dict(width_mm=list(WIDTH_MM), height_mm=HEIGHT_MM, min_engagement_mm=MIN_ENGAGEMENT_MM),
                cases={name:screen(blob) for name,blob in cases.items()},
                scope="Centered rigid rectangular section, sampled planes only. Negative clearance "
                      "indicates projected interference at maximum width. No compliance, insertion "
                      "path, contact force or APP result is established.")


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
