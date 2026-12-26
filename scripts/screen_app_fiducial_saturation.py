"""Compare clipped and unclipped forward models on a synthetic sensor patch."""
import json

import numpy as np
from scipy.optimize import least_squares

from scripts import screen_app_fiducial_observability as info
from scripts import screen_app_fiducial_registration as registration

GAIN, OFFSET = 1.5, .1


def fit(kind, scale, seed, clipped_model, inject_noise=True):
    def signal(shift):
        return GAIN*info.area(registration.shifted_patch(kind, shift), scale)+OFFSET

    source = signal(registration.SHIFT)
    h, w = source.shape
    y, x = np.indices((h, w), dtype=float)
    xx, yy = (x-(w-1)/2)*scale, (y-(h-1)/2)*scale
    weight = np.exp(-(xx*xx+yy*yy)/(2*info.WINDOW_SIGMA_PX**2))
    mask = weight >= .1
    sigma = info.NOISE_STD/np.sqrt(weight)
    observed = source.copy()
    if inject_noise:
        observed += np.random.default_rng(seed).normal(size=source.shape)*sigma
    observed = np.clip(observed, 0, 1)
    saturation = float(np.mean((source[mask] <= 0) | (source[mask] >= 1)))

    def residual(shift):
        predicted = signal(shift)
        if clipped_model:
            predicted = np.clip(predicted, 0, 1)
        return ((predicted-observed)/sigma)[mask]

    result = least_squares(residual, [0., 0.], bounds=(-2., 2.),
                           xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=80)
    singular = np.linalg.svd(result.jac, compute_uv=False)
    rank = int(np.sum(singular > max(1e-8, singular[0]*1e-8)))
    if not result.success or not np.isfinite(result.x).all() or rank < 2:
        return dict(status="unresolved", rank=rank, saturated_fraction=saturation)
    return dict(status="measured", rank=rank, saturated_fraction=saturation,
                error_source_px=(result.x-registration.SHIFT).tolist())


def audit():
    rows = []
    for kind in ("flat", "edge", "corner"):
        for scale in info.SCALES:
            for clipped in (False, True):
                trials = [dict(seed=s, **fit(kind, scale, s, clipped)) for s in registration.SEEDS]
                errors = [r["error_source_px"] for r in trials if r["status"] == "measured"]
                rmse = float(np.sqrt(np.mean(np.sum(np.square(errors), axis=1)))) if errors else None
                rows.append(dict(kind=kind, scale=scale, clipped_model=clipped, trials=trials,
                                 noiseless_control=fit(kind, scale, 0, clipped, False),
                                 radial_rmse_source_px=rmse))
    return dict(schema="daedalus.app_fiducial_saturation.v1", gain=GAIN, offset=OFFSET,
                shift_source_px=list(registration.SHIFT), noise_std=info.NOISE_STD,
                seeds=list(registration.SEEDS), rows=rows,
                scope="Synthetic noise is added before clipping to [0,1]. The clipped predictor "
                      "approximates the mean near saturation. Gain and offset are known. "
                      "This is not a calibrated sensor or an APP result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
