"""Synthetic paired mark localization under pixel phase and read noise."""
import json
import numpy as np
from scipy.special import ndtr
from scripts.workcell_diagonal_entry import read

PARENT = "9e79633a5c330578cbf21c034391ef75b5cd2a989ea648cce38b3fea5e4e3763"
FIELD_UM = 180000
SIGMA_UM = 60
SEED = 400


def centroid(xy, sigma, noise):
    """Integrate an isolated Gaussian spot over unit square pixels."""
    grid = np.arange(-8,9)
    def profile(x):
        t = grid - x
        return np.sqrt(2*np.pi)*sigma*(ndtr((t+.5)/sigma)-ndtr((t-.5)/sigma))
    intensity = 220*np.outer(profile(xy[1]),profile(xy[0]))
    counts = np.clip(np.rint(intensity+noise),0,255)
    weights = np.where(counts>=10,counts,0)
    if not weights.sum():
        raise ValueError("Mark not detected")
    return np.array([weights.sum(axis=0)@grid, weights.sum(axis=1)@grid])/weights.sum()


def mark_errors(width, read_noise, positions_um, seed=SEED):
    pitch = FIELD_UM/width
    rng = np.random.default_rng(seed)
    phases = (np.indices((16,16)).reshape(2,-1).T+.5)/16-.5
    errors = []
    for phase in phases:
        pair = []
        for position in positions_um:
            xy = phase + np.asarray(position)/pitch
            origin = np.rint(xy)
            noise = rng.normal(0,read_noise,(17,17))
            estimate = origin+centroid(xy-origin,SIGMA_UM/pitch,noise)
            pair.append((estimate-xy)*pitch)
        errors.append(pair)
    return phases, np.array(errors)


def paired_errors(width, read_noise, span_um):
    return mark_errors(width,read_noise,[[-span_um/2,0],[span_um/2,0]])


def sample(width, read_noise, span_um, tolerance_um):
    pitch = FIELD_UM/width
    phases, err = paired_errors(width, read_noise, span_um)
    norms = np.linalg.norm(err,axis=2)
    vector = err[:,1]-err[:,0]+[span_um,0]
    yaw = np.arctan2(vector[:,1],vector[:,0])
    worst = int(np.argmax(norms.max(axis=1)))
    return dict(width_px=width, pitch_um=pitch, read_noise_counts=read_noise,
                phase_count=len(phases), pass_pairs=int((norms.max(axis=1)<=tolerance_um).sum()),
                peak_error_um=float(norms.max()), peak_abs_yaw_mrad=float(abs(yaw).max()*1000),
                worst_phase_index=worst, worst_phase_px=phases[worst].tolist(),
                worst_errors_um=err[worst].tolist())


def study():
    parent = json.loads(read("workcell-fiducial-budget-400.json", PARENT))
    span = parent["cases"][1]["span_m"]*1e6
    tolerance = parent["point_error_m"]*1e6
    return dict(schema="daedalus.workcell_mark_sampling.v1", parent_sha256=PARENT, span_um=span,
                tolerance_um=tolerance, field_um=FIELD_UM, sigma_um=SIGMA_UM, seed=SEED,
                cases=[sample(w,n,span,tolerance) for w in (1024,2048,4096) for n in (0,2)],
                scope="Synthetic orthographic image patches with known nearest-pixel windows. "
                      "One seeded Gaussian noise draw per phase and mark. No lens error, occlusion, "
                      "background or scale uncertainty. Sample maxima only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
