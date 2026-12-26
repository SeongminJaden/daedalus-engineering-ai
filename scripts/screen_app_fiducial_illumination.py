"""Test a synthetic affine illumination model in fiducial registration."""
import json

import numpy as np
from scipy.optimize import least_squares

from scripts import screen_app_fiducial_observability as info
from scripts import screen_app_fiducial_registration as registration

GAIN, OFFSET = .85, .07


def fit(kind, scale, seed, affine, inject_noise=True):
    base = registration.shifted_patch(kind, (0., 0.))
    bound = info.measure(base, scale)
    if bound["rank"] < 2:
        return dict(status="unresolved", rank=bound["rank"])
    source = GAIN*info.area(registration.shifted_patch(kind, registration.SHIFT), scale)+OFFSET
    h, w = source.shape
    y, x = np.indices((h, w), dtype=float)
    xx, yy = (x-(w-1)/2)*scale, (y-(h-1)/2)*scale
    weight = np.exp(-(xx*xx+yy*yy)/(2*info.WINDOW_SIGMA_PX**2))
    mask = weight >= .1
    sigma = info.NOISE_STD/np.sqrt(weight)
    observed = source.copy()
    if inject_noise:
        observed += np.random.default_rng(seed).normal(size=source.shape)*sigma

    def residual(params):
        predicted = info.area(registration.shifted_patch(kind, params[:2]), scale)
        if affine:
            predicted = params[2]*predicted+params[3]
        return ((predicted-observed)/sigma)[mask]

    initial = [0., 0., 1., 0.] if affine else [0., 0.]
    lower = [-2., -2., .5, -.3] if affine else [-2., -2.]
    upper = [2., 2., 1.5, .3] if affine else [2., 2.]
    result = least_squares(residual, initial, bounds=(lower, upper),
                           xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=80)
    singular = np.linalg.svd(result.jac, compute_uv=False)
    rank = int(np.sum(singular > singular[0]*1e-8))
    if not result.success or not np.isfinite(result.x).all() or rank < len(initial):
        return dict(status="unresolved", rank=rank)
    return dict(status="measured", rank=rank, estimate_source_px=result.x[:2].tolist(),
                error_source_px=(result.x[:2]-registration.SHIFT).tolist(),
                illumination=result.x[2:].tolist() if affine else None)


def audit():
    rows = []
    for kind in ("flat", "edge", "corner"):
        for scale in info.SCALES:
            for affine in (False, True):
                trials = [dict(seed=seed, **fit(kind, scale, seed, affine)) for seed in registration.SEEDS]
                errors = [r["error_source_px"] for r in trials if r["status"] == "measured"]
                rmse = float(np.sqrt(np.mean(np.sum(np.square(errors), axis=1)))) if errors else None
                rows.append(dict(kind=kind, scale=scale, affine=affine, trials=trials,
                                 noiseless_control=fit(kind, scale, 0, affine, False),
                                 radial_rmse_source_px=rmse))
    return dict(schema="daedalus.app_fiducial_illumination.v1",
                shift_source_px=list(registration.SHIFT), gain=GAIN, offset=OFFSET,
                seeds=list(registration.SEEDS), noise_std=info.NOISE_STD, rows=rows,
                scope="Known analytic synthetic template with a global gain and offset. "
                      "Paired noise tests fixed illumination against joint estimation. "
                      "No real lighting, detector or APP performance is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
