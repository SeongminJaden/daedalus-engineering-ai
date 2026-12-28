"""Bound false interpolation findings from an offset candidate capture clock."""
import json
import math

from scripts import screen_tag_turn_interpolation as control


def screen(radius_px, offset_s, threshold_px=5.):
    if not all(math.isfinite(v) and v > 0 for v in (radius_px, threshold_px)):
        raise ValueError("Invalid projection or threshold")
    # At a key boundary STEP may jump. Only admit the open half-interval.
    if not 0 <= offset_s < .125:
        raise ValueError("Clock uncertainty reaches a key")
    chord = lambda t: 2 * radius_px * math.sin(math.radians(120) * t / 2)
    drift = chord(offset_s)
    held = chord(.125)
    return dict(offset_s=offset_s, linear_max_px=drift, step_px=held,
                separates=drift <= threshold_px < held)


def report():
    source = control.report()
    return dict(schema="daedalus.tag_turn_clock.v1", candidate_sha256=source["candidate_sha256"],
                moving_midpoints_s=source["midpoint_s"][1:], threshold_px=5.,
                cases=[screen(source["projected_radius_px"], 1 / fps) for fps in (15, 30, 60)],
                scope="One candidate frame of offset against exact source midpoints at nominal 120 deg/s. "
                      "Overhead pinhole only. No visibility, detector or service assessment.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
