"""Bound clearance of a cylindrical support above the spherical probe."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_spherical_tip import RADIUS, ROOT, archive, scene
from scripts.workcell_sphere_offsets import PARENT

LENGTH = 150
STEM_RADIUS = 3
STEP = 10


def swept_box(z, start, stop, angle, error):
    """Enclose every translated and rotated disk between two axial stations in mm."""
    if not 0 <= angle <= 90 or not 0 <= start < stop <= LENGTH:
        raise ValueError("Invalid tilt or axial segment")
    a = np.radians(angle)
    extent = stop*np.sin(a)+STEM_RADIUS
    vertical = STEM_RADIUS*np.sin(a)
    low = np.array([25-extent, 770+RADIUS-.25+start*np.cos(a)-vertical, z-extent])
    high = np.array([1125+extent, 770+RADIUS+.1+stop+vertical, z+extent])
    return low-error, high+error


def clearance(lower, upper, z, angle, error):
    bounds = []
    for start in range(0, LENGTH, STEP):
        a, b = swept_box(z, start, start+STEP, angle, error)
        delta = np.maximum(lower-b, a-upper)
        gaps = np.linalg.norm(delta.clip(min=0), axis=1)
        bounds.append(float(gaps.min()))
    return dict(lower_mm=min(bounds), limiting_start_mm=int(np.argmin(bounds))*STEP,
                segment_bounds_mm=bounds)


def study(export):
    ball = archive("workcell-web-400-spherical-tip.json", PARENT)
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    registration = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    source = archive("workcell-web-400-cable-sweep.json", registration["parent_sha256"])
    if ball["radius_mm"] != RADIUS:
        raise ValueError("Changed probe radius")
    cases = {}
    for key, path in (("source", ROOT/"complex-workcell-001.glb"),
                      ("export", export)):
        triangles = scene(path, source["sha256"][key])*1000
        lower, upper = triangles.min(axis=1), triangles.max(axis=1)
        cases[key] = {str(angle):[clearance(lower, upper, 103-9*i, angle, ball["xyz_error_mm"])
                                  for i in range(8)] for angle in (0, 2.5)}
    return dict(schema="daedalus.probe_stem.v1", parent_sha256=PARENT,
                length_mm=LENGTH, radius_mm=STEM_RADIUS, step_mm=STEP, cases=cases,
                scope="Cylinder from ball center along +Y. All azimuths within tilt limit. "
                "Bottom clearances from -250 to +100 µm. Triangle box distances bound "
                "stem clearance only. Zero is inconclusive. No mount or deflection.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
