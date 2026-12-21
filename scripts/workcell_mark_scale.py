"""Propagate an image-to-world scale calibration error with known tray dimensions."""
import json
import numpy as np

from scripts.workcell_mark_insertion import PARENT, displacement, fixture, paired_errors, read

REFERENCE = "7f7c8d7867613042363c303ddf348ad45fe759eec2387f8be900d8427c1e6556"


def calibrate(errors, span, centre, ppm, estimate, *, actual_span=None):
    """All positions use a common length unit relative to the optical origin."""
    nominal = np.array([[-span/2,0],[span/2,0]]) + centre
    actual = span if actual_span is None else actual_span
    if not (np.isfinite(actual) and actual > 0 and span > 0):
        raise ValueError("Invalid mark spacing")
    measured = (np.array([[-actual/2,0],[actual/2,0]]) + centre + errors)*(1 + ppm*1e-6)
    lengths = np.linalg.norm(measured[:,1]-measured[:,0],axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths<=0) or ppm<=-1e6:
        raise ValueError("Invalid scale or baseline")
    if estimate:
        measured *= (span/lengths)[:,None,None]
    return measured - nominal


def summarize(residual, span, phases, geometry):
    _, names, arms, offsets, normals, support = geometry
    commands = offsets + displacement(residual*1e-6,span*1e-6,arms)
    gaps = ((support-commands@normals.T).min(axis=2)-.00998)*1e6
    i,j = np.unravel_index(gaps.argmin(),gaps.shape)
    return dict(contacts=int((gaps<=0).sum()), affected_phases=int((gaps<=0).any(axis=1).sum()),
                worst_gap_um=float(gaps[i,j]), site=names[j], phase=phases[i].tolist(),
                offset_m=commands[i,j].tolist())


def study():
    ref = json.loads(read("workcell-mark-insertion-400.json",REFERENCE))
    camera = json.loads(read("workcell-mark-sampling-400.json",PARENT))
    geometry = fixture()
    digest = geometry[0]
    if digest!=ref["source_sha256"] or ref["parent_sha256"]!=PARENT:
        raise ValueError("Changed camera or fixture")
    span = camera["span_um"]
    cases = []
    for width in (2048,4096):
        phases, errors = paired_errors(width,2,span)
        for ppm in (-1000,0,1000):
            for estimate in (False,True):
                residual = calibrate(errors,span,[0.,15000.],ppm,estimate)
                cases.append(dict(width_px=width, scale_error_ppm=ppm, estimate_scale=estimate,
                                  **summarize(residual, span, phases, geometry)))
    return dict(schema="daedalus.workcell_mark_scale.v1", reference_sha256=REFERENCE,
                centre_um=[0,15000], span_um=span, decisions_per_case=ref["decisions_per_case"],
                cases=cases, scope="Synthetic noisy phase residuals held fixed. Uniform conversion "
                "error about a known optical origin. The estimated variant assumes exact mark spacing. "
                "No optical distortion or physical measurement.")


if __name__=="__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
