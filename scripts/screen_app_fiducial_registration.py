"""Fit synthetic fiducial translations and compare with local information bounds."""
import hashlib
import json

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares

from scripts import screen_app_fiducial_observability as info

SHIFT = (.37, -.28)
SEEDS = tuple(range(16))


def shifted_patch(kind, shift):
    y, x = np.indices((128, 128), dtype=float)
    x, y = x-63.5-shift[0], y-63.5-shift[1]
    sx, sy = (1+np.tanh(x/1.2))/2, (1+np.tanh(y/1.2))/2
    if kind == "flat":
        return np.full_like(x, .5)
    if kind == "edge":
        return .2+.6*sx
    if kind == "corner":
        return .2+.6*sx*sy
    raise ValueError("Unknown fiducial")


def fit(kind, scale, seed, noise=info.NOISE_STD, inject_noise=True):
    template = info.area(shifted_patch(kind, (0., 0.)), scale)
    source = info.area(shifted_patch(kind, SHIFT), scale)
    bound = info.measure(shifted_patch(kind, (0., 0.)), scale, noise)
    if bound["rank"] < 2:
        return dict(status="unresolved", rank=bound["rank"])
    h, w = template.shape
    y, x = np.indices((h, w), dtype=float)
    xx, yy = (x-(w-1)/2)*scale, (y-(h-1)/2)*scale
    weight = np.exp(-(xx*xx+yy*yy)/(2*info.WINDOW_SIGMA_PX**2))
    mask = weight >= .1
    sigma = noise/np.sqrt(weight)
    observed = source.copy()
    if inject_noise:
        observed += np.random.default_rng(seed).normal(size=source.shape)*sigma
    def residual(shift):
        pred = map_coordinates(template, [y-shift[1]/scale, x-shift[0]/scale],
                               order=1, mode="nearest")
        return ((pred-observed)/sigma)[mask]
    result = least_squares(residual, [0., 0.], bounds=(-2., 2.),
                           xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=80)
    if not result.success or not np.isfinite(result.x).all():
        return dict(status="unresolved", rank=bound["rank"])
    return dict(status="measured", rank=bound["rank"], estimate_source_px=result.x.tolist(),
                error_source_px=(result.x-SHIFT).tolist(),
                local_bound_worst_std_px=bound["worst_std_source_px"])


def audit():
    rows = []
    for kind in ("flat", "edge", "corner"):
        for scale in info.SCALES:
            trials = [dict(seed=seed, **fit(kind, scale, seed)) for seed in SEEDS]
            errors = [r["error_source_px"] for r in trials if r["status"] == "measured"]
            rmse = float(np.sqrt(np.mean(np.sum(np.square(errors), axis=1)))) if errors else None
            control = fit(kind, scale, 0, inject_noise=False)
            rows.append(dict(kind=kind, scale=scale, trials=trials, noiseless_control=control,
                             radial_rmse_source_px=rmse))
    return dict(schema="daedalus.app_fiducial_registration.v1", shift_source_px=list(SHIFT),
                noise_std=info.NOISE_STD, seeds=list(SEEDS), rows=rows,
                scope="Known synthetic template, bilinear interpolation and weighted least squares. "
                      "Independent Gaussian noise follows the specified window variance. "
                      "This is a local registration control, not a real detector or APP result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
