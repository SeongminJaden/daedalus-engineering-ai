"""Compare discrete subray quadrature against an infinite strip through a square pixel."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_seam_footprint import (ANGLES, LAYOUTS, MIN_CHANGE, ROOT, SHIFTS,
                                             controls_for_edges, coordinates, coverage, opening)
from scripts.workcell_seam_roll import PITCH

PRIOR = "83a45de6da45136c983b5abbf93873386fb6aa15fd1a47a9a3b50921c2c1bc07"


def projected_cdf(x, a, b):
    """Area fraction below x for the sum of two centered uniforms of widths a and b."""
    a, b = sorted((abs(a), abs(b)), reverse=True)
    if not a:
        raise ValueError("Zero pixel extent")
    if b <= 1e-12*a:
        return np.clip(x/a + .5, 0., 1.)
    t = np.clip(x + (a+b)/2, 0., a+b)
    return np.where(t < b, t*t/(2*a*b),
                    np.where(t <= a, (t-b/2)/a, 1-(a+b-t)**2/(2*a*b)))


def strip_area(normal, width_um):
    distance = (coordinates(normal, 1)[:, :, 0] @ normal)*1e6
    parts = []
    for angle, centers in zip(ANGLES, np.split(distance, len(ANGLES)), strict=True):
        theta = np.deg2rad(angle)
        c, s = np.cos(theta), np.sin(theta)
        a, b = (np.array([[c, s], [-s, c]]) @ normal)*PITCH*1e6
        parts.append(projected_cdf(width_um-centers, a, b)-projected_cdf(-centers, a, b))
    return np.vstack(parts)


def study():
    raw = (ROOT / "workcell-seam-footprint-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Changed coverage archive")
    prev = json.loads(raw)
    if prev["minimum_change"] != MIN_CHANGE:
        raise ValueError("Changed coverage limit")
    rows = []
    for _, face, ref, normal, center in controls_for_edges():
        for width in (1.5, 2):
            _, blob, mesh, offsets = opening(ref, normal, width)
            if np.ptp(offsets) > 1e-8:
                raise ValueError("Nonuniform opening")
            actual = float(offsets.mean())
            area = strip_area(normal, actual)
            expected = area.max(axis=1) >= MIN_CHANGE
            checks = []
            for n in (4, 8, 16, 32):
                # Dense grids use only the strip model.
                grid = coordinates(normal, n)
                projection = (grid @ normal)*1e6
                estimate = ((projection >= 0) & (projection <= actual)).mean(axis=-1)
                if n <= 16:
                    measured = abs(coverage(ref, center, grid)-coverage(mesh, center, grid))
                    if not np.array_equal(measured, estimate):
                        raise ValueError("Projected strip disagrees with mesh coverage")
                detected = estimate.max(axis=1) >= MIN_CHANGE
                if n in (4, 8):
                    old, = (r for r in prev["results"] if r["face"] == face and r["width_um"] == width)
                    counts = detected.reshape(len(ANGLES), len(LAYOUTS), len(SHIFTS)).sum(axis=(0, 2))
                    if counts.tolist() != [old["detections"][str(n)][k] for k in LAYOUTS]:
                        raise ValueError("Changed baseline counts")
                checks.append(dict(side=n, mesh_checked=n<=16, detections=int(detected.sum()),
                                   false_positive=int((detected & ~expected).sum()),
                                   false_negative=int((~detected & expected).sum()),
                                   max_area_error=float(abs(estimate-area).max())))
                del grid, projection
            rows.append(dict(face=face, width_um=width, decoded_um=actual, candidate_sha256=sha256(blob).hexdigest(),
                             strip_detections=int(expected.sum()), views=len(expected), checks=checks))
    return dict(schema="daedalus.seam_area.v1", prior_sha256=PRIOR, minimum_change=MIN_CHANGE, results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
