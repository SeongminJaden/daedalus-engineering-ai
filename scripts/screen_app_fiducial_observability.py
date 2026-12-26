"""Screen local translation observability of synthetic inspection fiducials."""
import hashlib
import json

import numpy as np

SCALES = (1, 2, 4)
NOISE_STD = 2/255
WINDOW_SIGMA_PX = 24.


def patches():
    y, x = np.indices((128, 128), dtype=float)
    x, y = x-63.5, y-63.5
    sx = (1+np.tanh(x/1.2))/2
    sy = (1+np.tanh(y/1.2))/2
    return dict(flat=np.full_like(x, .5), edge=.2+.6*sx, corner=.2+.6*sx*sy)


def area(image, scale):
    a = np.asarray(image, float)
    if (a.ndim != 2 or not np.isfinite(a).all() or type(scale) is not int or scale < 1
            or any(d % scale for d in a.shape) or min(a.shape)//scale < 4):
        raise ValueError("Invalid image or integer scale")
    h, w = a.shape
    return a.reshape(h//scale, scale, w//scale, scale).mean(axis=(1, 3))


def measure(image, scale, noise=NOISE_STD):
    if not np.isfinite(noise) or noise <= 0:
        raise ValueError("Positive finite noise required")
    sampled = area(image, scale)
    gy, gx = np.gradient(sampled, float(scale), float(scale))
    h, w = sampled.shape
    y, x = np.indices((h, w), dtype=float)
    x, y = (x-(w-1)/2)*scale, (y-(h-1)/2)*scale
    weight = np.exp(-(x*x+y*y)/(2*WINDOW_SIGMA_PX**2))
    gradients = np.stack((gx, gy), axis=-1).reshape(-1, 2)
    fisher = (gradients.T * weight.ravel()) @ gradients / noise**2
    eigenvalues = np.linalg.eigvalsh(fisher)
    rank = int(np.sum(eigenvalues > max(1e-12, eigenvalues[-1]*1e-10)))
    covariance = np.linalg.inv(fisher) if rank == 2 else None
    return dict(scale=scale, dimensions=[w, h], fisher=fisher.tolist(), rank=rank,
                covariance_source_px2=covariance.tolist() if covariance is not None else None,
                worst_std_source_px=float(1/np.sqrt(eigenvalues[0])) if rank == 2 else None)


def audit():
    images = patches()
    return dict(schema="daedalus.app_fiducial_observability.v1", noise_std=NOISE_STD,
                window_sigma_source_px=WINDOW_SIGMA_PX,
                image_sha256={k:hashlib.sha256(v.astype("<f8").tobytes()).hexdigest() for k,v in images.items()},
                rows={name:[measure(image, s) for s in SCALES] for name,image in images.items()},
                scope="Approximate local translation Fisher information from finite-difference gradients. "
                      "The bound assumes a known template and independent Gaussian noise with variance "
                      "noise_std squared divided by the Gaussian window weight at each output pixel. "
                      "It is not detector accuracy, a real sensor calibration or an APP result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
