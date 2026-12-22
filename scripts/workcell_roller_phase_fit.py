"""Test facet phase plus translation against held-out WEB 400 roller depths."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_translation as fit

PARENT = "18c735e02dfb48bd808e4b21471ea245a7d507c80219283941283bdeaa2361cd"


def rotated(hull, degrees):
    a = np.deg2rad(degrees)
    c, s = np.cos(a), np.sin(a)
    points = hull @ np.array([[c, s], [-s, c]])
    top = points[points[:, 1] > 0]
    return top[top[:, 0].argsort()]


def optimize(hull, x, y):
    trials = []
    for angle in np.linspace(-7.5, 7.5, 61):
        profile = rotated(hull, angle)
        dx, dy, peak = fit.solve(profile, x, y)
        trials.append(dict(angle_deg=float(angle), dx_mm=dx, dy_mm=dy, peak_mm=peak))
    return min(trials, key=lambda r: (r["peak_mm"], abs(r["angle_deg"]), abs(r["dx_mm"])))


def study(directory):
    raw = (fit.prior.ROOT / "workcell-roller-translation-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed translation baseline")
    rows = []
    for old, patch in zip(json.loads(raw)["cases"], fit.patches(directory), strict=True):
        ref, hull, _, x, y, _ = patch
        if len(hull) != 24 or ref["roller"] != old["roller"]:
            raise ValueError("Unexpected roller polygon")
        best = optimize(hull, x[:9], y[:9])
        profile = rotated(hull, best["angle_deg"])
        residual = y - np.interp(x-best["dx_mm"], *profile.T) - best["dy_mm"]
        joint = optimize(hull, x, y)
        if joint["peak_mm"] > old["joint_refit_peak_mm"] + 1e-8:
            raise ValueError("Zero phase control missing")
        rows.append(dict(roller=ref["roller"], suffix_only=ref["suffix_only"], central=best,
                         held_peak_mm=float(abs(residual[9:]).max()), residuals_mm=residual.tolist(),
                         all_ray_refit=joint))
    return dict(schema="daedalus.roller_phase_fit.v1", parent_sha256=PARENT, cases=rows,
                scope="Archived WEB 400. Rotate source polygon about nominal center from -7.5 to "
                "+7.5 degrees in 0.25 degree increments. Optimize bounded X and free Y translation "
                "at each angle. Central nine rays select the fit before twelve outer rays are scored. "
                "Separate all-ray refit is diagnostic. No continuous angle or physical pose claim.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
