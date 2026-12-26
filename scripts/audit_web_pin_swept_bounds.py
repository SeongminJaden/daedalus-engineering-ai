"""Bound continuous separation of the two translating workcell pins with swept AABBs."""
import json

import numpy as np

from scripts import export_web_channel_candidate as export
from scripts.audit_web_visibility_return import geometry
from scripts.prepare_complex_workcell_motion import TRACKS


def segment_minimum(a, b, relative_start, relative_end):
    """Minimum distance between translating AABBs on one linear interval."""
    alo, ahi = np.asarray(a, float)
    blo, bhi = np.asarray(b, float)
    r0, r1 = np.asarray(relative_start, float), np.asarray(relative_end, float)
    if (any(v.shape != (3,) for v in (alo, ahi, blo, bhi, r0, r1))
            or not np.isfinite([alo, ahi, blo, bhi, r0, r1]).all()
            or np.any(alo > ahi) or np.any(blo > bhi)):
        raise ValueError("Expected finite ordered 3D bounds and offsets")
    # B moves relative to A. Axis gaps switch at these two crossings.
    low, high = alo - bhi, ahi - blo
    velocity = r1 - r0
    breaks = {0., 1.}
    for i in range(3):
        if velocity[i] != 0:
            breaks.update(float(t) for t in ((low[i]-r0[i])/velocity[i], (high[i]-r0[i])/velocity[i])
                          if 0 < t < 1)
    breaks = sorted(breaks)

    def separation(t):
        r = r0 + t * velocity
        return np.maximum(np.maximum(low-r, r-high), 0.)

    candidates = list(breaks)
    for left, right in zip(breaks, breaks[1:]):
        mid = (left + right) / 2
        r = r0 + mid * velocity
        active = (r < low) | (r > high)
        slope = np.where(r < low, -velocity, np.where(r > high, velocity, 0.))
        denominator = float(slope @ slope)
        if denominator:
            stationary = mid - float(separation(mid) @ slope) / denominator
            if left < stationary < right:
                candidates.append(stationary)
    return min((float(np.linalg.norm(separation(t))), t) for t in candidates)


def audit():
    blob, manifest = export.candidate()
    _, pins, motion = geometry(blob)
    first, second = TRACKS
    # geometry() has removed each pin's static translation.
    bounds = [pins[n].bounds for n in (first, second)]
    _, ta, xa = motion[first]
    _, tb, xb = motion[second]
    times = sorted(set(ta.tolist() + tb.tolist()))

    def relative(t):
        interp = lambda keys, xyz: np.array([np.interp(t, keys, xyz[:, i]) for i in range(3)])
        return interp(tb, xb) - interp(ta, xa)

    rows = []
    for start, end in zip(times, times[1:]):
        gap, fraction = segment_minimum(*bounds, relative(start), relative(end))
        rows.append(dict(start_s=start, end_s=end, lower_bound_mm=gap*1000,
                         witness_s=start+fraction*(end-start)))
    minimum = min(rows, key=lambda r: r["lower_bound_mm"])
    return dict(schema="daedalus.web_pin_swept_bounds.v1", source_sha256=manifest["glb_sha256"],
                pins=[first, second], intervals=rows, minimum_lower_bound_mm=minimum["lower_bound_mm"],
                scope="Continuous AABB lower bound for the two linearly translating pins only. "
                      "Positive bounds exclude pin-to-pin surface contact in this model. "
                      "Zero is inconclusive. Static obstacles, rotation and service output are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
