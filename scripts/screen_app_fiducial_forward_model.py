"""Separate interpolation bias from synthetic fiducial registration noise."""
import json

import numpy as np
from scipy.optimize import least_squares

from scripts import screen_app_fiducial_observability as info
from scripts import screen_app_fiducial_registration as registration


def fit(kind, scale, seed, inject_noise=True):
    base = registration.shifted_patch(kind, (0., 0.))
    bound = info.measure(base, scale)
    if bound["rank"] < 2:
        return dict(status="unresolved", rank=bound["rank"])
    source = info.area(registration.shifted_patch(kind, registration.SHIFT), scale)
    h, w = source.shape
    y, x = np.indices((h, w), dtype=float)
    xx, yy = (x-(w-1)/2)*scale, (y-(h-1)/2)*scale
    weight = np.exp(-(xx*xx+yy*yy)/(2*info.WINDOW_SIGMA_PX**2))
    mask = weight >= .1
    sigma = info.NOISE_STD/np.sqrt(weight)
    observed = source.copy()
    if inject_noise:
        observed += np.random.default_rng(seed).normal(size=source.shape)*sigma

    def residual(shift):
        predicted = info.area(registration.shifted_patch(kind, shift), scale)
        return ((predicted-observed)/sigma)[mask]

    result = least_squares(residual, [0., 0.], bounds=(-2., 2.),
                           xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=80)
    if not result.success or not np.isfinite(result.x).all():
        return dict(status="unresolved", rank=bound["rank"])
    return dict(status="measured", rank=bound["rank"], estimate_source_px=result.x.tolist(),
                error_source_px=(result.x-registration.SHIFT).tolist())


def audit():
    rows = []
    for kind in ("flat", "edge", "corner"):
        for scale in info.SCALES:
            trials = [dict(seed=seed, **fit(kind, scale, seed)) for seed in registration.SEEDS]
            errors = [r["error_source_px"] for r in trials if r["status"] == "measured"]
            rmse = float(np.sqrt(np.mean(np.sum(np.square(errors), axis=1)))) if errors else None
            rows.append(dict(kind=kind, scale=scale, trials=trials,
                             noiseless_control=fit(kind, scale, 0, False),
                             bilinear_noiseless_control=registration.fit(kind, scale, 0, inject_noise=False),
                             radial_rmse_source_px=rmse))
    return dict(schema="daedalus.app_fiducial_forward_model.v1",
                shift_source_px=list(registration.SHIFT), seeds=list(registration.SEEDS),
                noise_std=info.NOISE_STD, rows=rows,
                scope="Known analytic synthetic template integrated over output pixels at each "
                      "candidate shift. Paired Gaussian noise matches the bilinear control. "
                      "This oracle isolates interpolation bias and does not measure a real detector or APP.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
