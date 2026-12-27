"""Screen full-exposure shutter intersections for unknown periodic frame phase."""
import hashlib
import json
import math
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "docs/physical_ai/shutter-ray-intervals-v1.json"
SHA = "1f4dad8f315462397c6dbe1df26b86ca11ed52593ec7591e384a358d7ec5a706"


def phase_coverage(start, end, fps, shutter_fraction):
    """Measure phases for which a whole rectangular exposure fits in [start,end]."""
    if (type(fps) is not int or fps <= 0 or
            any(type(v) not in (int, float) or not math.isfinite(v)
                for v in (start, end, shutter_fraction)) or end < start or not 0 < shutter_fraction <= 1):
        raise ValueError("Invalid interval or camera timing")
    period = 1 / fps
    exposure = shutter_fraction * period
    width = max(0., end - start - exposure)
    covered = min(period, width)
    return dict(fps=fps, exposure_s=exposure, period_s=period,
                full_exposure_center_window_s=[start+exposure/2, end-exposure/2] if width > 0 else None,
                covered_phase_s=covered, phase_fraction=covered/period,
                every_phase_covered=width >= period)


def audit():
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Changed ray interval evidence")
    data = json.loads(raw)
    rays = data["rays"]
    spans = [r["blocked_s"] for r in rays if r["target_hit"]]
    if len(spans) != data["target_rays"] or not spans or any(s is None for s in spans):
        raise ValueError("Incomplete target ray intervals")
    start, end = max(s[0] for s in spans), min(s[1] for s in spans)
    if start > end or [start, end] != data["all_ray_blocked_interval_s"]:
        raise ValueError("Inconsistent common interval")
    return dict(schema="daedalus.shutter_exposure_phase.v1", source_sha256=data["source_sha256"],
                interval_report_sha256=SHA, common_interval_s=[start, end],
                shutter_fraction=.5, cases=[phase_coverage(start, end, fps, .5) for fps in (30, 60)],
                scope="Phase coverage is the fraction of possible frame-center phases modulo one period "
                      "with a full rectangular exposure inside the common shutter-only interval. "
                      "It is a lower bound on this fixed-ray condition, not rendered visibility or detection.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
