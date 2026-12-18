"""Shift coarse encoder grid origins over a fixed factorial set on matched delayed histories."""
from concurrent.futures import ProcessPoolExecutor
import itertools
import json
import math

import numpy as np
from .embodiment_encoder_cross import history_digest
from .embodiment_encoder_pair import ROOT, WINDOW, estimate, predict, qualified_designs, replay
from .embodiment_mass_swap import PAIR_SHA256, source

ORIGINS = (0.,.25,.5,.75)
STEP = 2*math.pi/4096


def quantized_history(history, qp, vp):
    if not all(math.isfinite(p) and 0<=p<1 for p in (qp,vp)):
        raise ValueError("Grid phases must be finite fractions in [0,1)")
    def channel(values,step,phase):
        return ((np.rint(np.asarray(values)/step-phase)+phase)*step).tolist()
    return [dict(row,q_rad=channel(row["q_rad"],STEP,qp),qd_rad_s=channel(row["qd_rad_s"],.01,vp))
            for row in history]


def arm_case(role):
    prior = source()[role]
    _, choice, arm, design = next(row for row in qualified_designs() if row[0]==role)
    if choice["design_sha256"]!=prior["design_sha256"]:
        raise ValueError("Frozen design mismatch")
    samples = []
    def capture(history):
        for row in history[-(WINDOW+1):]:
            samples.append({k:row[k] for k in ("start_s","end_s","q_rad","qd_rad_s","applied_nm")})
        return .5
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=1,hold_mass_estimator=capture)
    sites = []
    for qp,vp in itertools.product(ORIGINS, repeat=2):
        fit = estimate(arm,quantized_history(samples,qp,vp))
        sites.append(dict(position_phase=qp,velocity_phase=vp,**fit))
    zero = sites[0]["mass_kg"]
    if zero is not None and not math.isclose(zero,prior["estimation"]["mass_kg"],abs_tol=1e-11,rel_tol=0):
        raise ValueError("Zero-origin fit differs from paired archive")
    return dict(role=role,design_sha256=choice["design_sha256"],input_history=samples,
                history_sha256=history_digest(samples),replay_status=run["status"],stop_joints=run["stop_joints"],fits=sites)


def compare(cases, truth):
    fits = [{(r["position_phase"],r["velocity_phase"]):r["mass_kg"] for r in c["fits"]} for c in cases]
    rows = []
    for q,v in itertools.product(ORIGINS,repeat=2):
        a,b = [table[q,v] for table in fits]
        valid = a is not None and b is not None
        rows.append(dict(position_phase=q,velocity_phase=v,candidate_minus_baseline_mass_kg=a-b if valid else None,
                         candidate_minus_baseline_absolute_error_kg=abs(a-truth)-abs(b-truth) if valid else None))
    stats = {}
    for key in ("candidate_minus_baseline_mass_kg","candidate_minus_baseline_absolute_error_kg"):
        values = [row[key] for row in rows if row[key] is not None]
        zero = rows[0][key]
        stats[key] = dict(valid=len(values),missing=len(rows)-len(values),
                          minimum=min(values,default=None),maximum=max(values,default=None),
                          median=float(np.median(values)) if values else None,
                          strict_reversals_vs_zero=(sum(x*zero<0 for x in values) if zero else None),
                          ties=sum(x==0 for x in values))
    return dict(rows=rows,summary=stats)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(arm_case,("candidate","baseline")))
    return dict(schema="daedalus.encoder_origin.v1",paired_fit_sha256=PAIR_SHA256,physical_payload_kg=.55,
                position_step_rad=STEP,velocity_step_rad_s=.01,origins_step_fractions=ORIGINS,
                cases=cases,paired=compare(cases,.55),
                scope="Six axes share one position phase and one velocity phase. Both arms use identical phase pairs. "
                      "Deterministic factorial samples with ties-to-even rounding. The estimator alone sees shifted grids. "
                      "No hold ranking or probability weighting is implied.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
