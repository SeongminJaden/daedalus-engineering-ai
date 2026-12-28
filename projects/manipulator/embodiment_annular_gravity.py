"""Decompose joint duty using holding torque at the left edge of each applied interval."""
import json

import numpy as np
from physics.dynamics.equations import gravity_torques
from . import embodiment_annular_sequence_duty as sequence
from . import embodiment_annular_return as returning
from .embodiment_behavior_clone_payload_terms import terms


SOURCE = ("embodiment-annular-sequence-duty-v1.json",
          "cffb6bad19090fab27d3094c64be3d7114d3a00cfd7d71dc014f35b2bb079d07")


def decompose(applied, gravity):
    t, g = map(lambda x: np.asarray(x, dtype=float), (applied, gravity))
    if (t.shape != g.shape or t.ndim != 2 or t.shape[0] == 0 or t.shape[1] != 6
            or not np.isfinite(t).all() or not np.isfinite(g).all()):
        raise ValueError("Expected equally sized finite six-axis trajectories")
    residual = t-g
    t2, g2, r2 = [np.mean(v*v, axis=0) for v in (t,g,residual)]
    cross = 2*np.mean(g*residual,axis=0)
    error = np.abs(t2-(g2+r2+cross))
    if not np.allclose(t2,g2+r2+cross,rtol=1e-12,atol=1e-12):
        raise ValueError("Mean-square identity failed")
    return dict(applied_rms_nm=np.sqrt(t2).tolist(), gravity_rms_nm=np.sqrt(g2).tolist(),
                residual_rms_nm=np.sqrt(r2).tolist(), twice_mean_gravity_residual_nm2=cross.tolist(),
                applied_mean_square_nm2=t2.tolist(), gravity_mean_square_nm2=g2.tolist(),
                residual_mean_square_nm2=r2.tolist(), max_closure_error_nm2=float(max(error)))


def report(root=sequence.io.ROOT):
    refs=(SOURCE,sequence.SECOND,sequence.ARC,sequence.prior.RETURN)
    duty, new, ring, ret = [sequence.io.read(root,*ref) for ref in refs]
    if any(duty["sources"][n]!=h for n,h in refs[1:]) or new["protocol"]["payload_kg"] != .110:
        raise ValueError("Different sequence provenance or payload")
    arms=returning.arc.arms
    nominal=arms.io.pinned(arms.loaded.source.AK70)
    dowel=arms.loaded.enc.cam.seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    long_arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    short_arm,_,_=arms.short.intervention.design_pair(geo,bc,nominal)
    cases={}
    for name,arm in zip(returning.prior.NAMES,(long_arm,short_arm),strict=True):
        first,returned,second=ring["cases"][name],ret["cases"][name],new["cases"][name]
        sequence.chain(first,returned,second)
        expected=duty["cases"][name]["observed"]
        runs=[p["run"] for p in first["segments"]]+[returned["run"]]+[p["run"] for p in second["segments"]]
        ids=[run["trace_sha256"] for run in runs]
        design=duty["cases"][name]["design"]
        if ids!=expected["trace_ids"] or geo.properties(arm)["design_sha256"]!=design["arm_sha256"]:
            raise ValueError("Wrong plant or trace sequence")
        bare, payload, applied = [], [], []
        for run in runs:
            for row in run["trace"][:-1]:
                q=np.asarray(row["q_rad"])
                bare.append(gravity_torques(arm,q,2700.))
                payload.append(terms(arm,q,np.zeros_like(q),.110)[1])
                applied.append(row["command"]["applied_nm"])
        loaded=decompose(applied,np.add(bare,payload))
        reference=[a["rms_nm"] for a in expected["axes"]]
        if len(applied)!=192 or not np.allclose(loaded["applied_rms_nm"],reference,rtol=0,atol=1e-12):
            raise ValueError("Wrong duration or archived duty mismatch")
        cases[name]=dict(design=design,trace_ids=ids,intervals=len(applied),payload_gravity_rms_nm=
                         np.sqrt(np.mean(np.square(payload),axis=0)).tolist(),
                         loaded_gravity=loaded,arm_only_gravity=decompose(applied,bare))
    return dict(schema="daedalus.annular-gravity.v1",sources=dict((*refs,arms.loaded.source.AK70)),cases=cases,
                density_kg_m3=2700.,payload_kg=.110,duration_s=6.,controller_hz=32,
                scope="Both decompositions use the same archived applied torque. The gravity reference uses each "
                      "achieved left-edge joint position, with or without the 110 g point mass at the TCP. "
                      "Residual is applied minus that reference. Mean-square torque equals gravity square plus "
                      "residual square plus twice their signed mean product. Equal tick weights. No unloaded "
                      "motion, within-tick gravity integration, counterbalance, thermal model or causal savings.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True,indent=2,allow_nan=False))
