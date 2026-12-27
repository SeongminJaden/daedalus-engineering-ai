"""Attribute registered encoder endpoint loads to the arm and fixed TCP payload."""
import json
import math

import numpy as np
from . import embodiment_encoder_index_target as encoder

SOURCE = ("embodiment-encoder-index-target-v1.json",
          "5026f8d9e8b197e2563a428e019353a17a326fdea96cff08a912a6dda0f3c103")
PAYLOADS_KG = (0.,.100,.125,.150)


def torque_interval(empty_nm, loaded_nm, cap_nm, payload_kg):
    """Intersect per-joint signed holding inequalities for one posture and point load."""
    a,b = np.asarray(empty_nm),np.asarray(loaded_nm)
    if (a.shape!=b.shape or a.ndim!=1 or not a.size or not np.isfinite([*a,*b,cap_nm,payload_kg]).all()
            or cap_nm<=0 or payload_kg<=0):
        raise ValueError("Invalid signed load vectors or limits")
    lo,hi = 0.,payload_kg
    for intercept,slope in zip(a,(b-a)/payload_kg,strict=True):
        if slope==0.:
            if abs(intercept)>cap_nm:
                return None
            continue
        bounds = sorted(((-cap_nm-intercept)/slope,(cap_nm-intercept)/slope))
        lo,hi = max(lo,bounds[0]),min(hi,bounds[1])
        if lo>hi:
            return None
    return [lo,hi]


def report():
    io = encoder.io
    evidence = io.pinned(SOURCE)
    p = evidence["plan"]
    src = encoder.cam.seq.prior.replay.source
    donor = io.pinned(src.NOMINAL)
    if (io.digest(p)!=evidence["plan_sha256"] or p["sources"][src.NOMINAL[0]]!=src.NOMINAL[1]
            or p["loaded_payload_kg"]!=PAYLOADS_KG[-1] or p["fixture"]["goal_m"]!=encoder.goal()):
        raise ValueError("Changed encoder experiment")
    dowel = encoder.cam.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    design_offsets = dict(dowel.LENGTHS)
    caps = p["caps"]
    rows = []
    for source in evidence["rows"]:
        endpoint = source["endpoint"]
        q = np.asarray(endpoint["q_rad"])
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),design_offsets[source["design"]]),tuple(donor["section_mm"]))
        props = geo.properties(arm)
        if props["design_sha256"]!=source["design_sha256"] or endpoint["q_rad"]!=source["ik"]["retarget_q_rad"]:
            raise ValueError("Changed design or IK solution")
        elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm"]
        samples = []
        for kg in PAYLOADS_KG:
            load = dowel.static_at(arm,props["beam"],elbow,q,kg)
            checks = dict(endpoint["checks"],holding=load["torque_nm"]<=caps["requested_torque_nm"],
                          stress=load["stress_pa"]<=caps["stress_pa"],
                          displacement=load["displacement_m"]<=p["limits"]["displacement_limit_m"])
            samples.append(dict(payload_kg=kg,load=load,checks=checks,eligible=all(checks.values())))
        if samples[-1]["load"]!=endpoint["load"] or samples[-1]["checks"]!=endpoint["checks"]:
            raise ValueError("150 g control did not reproduce")
        empty,full = [np.array(s["load"]["holding_nm"]) for s in (samples[0],samples[-1])]
        for s in samples:
            if not np.allclose(empty+(full-empty)*s["payload_kg"]/.150,s["load"]["holding_nm"],atol=1e-12,rtol=0):
                raise ValueError("Nonaffine signed torque")
        eligible = [s["payload_kg"] for s in samples if s["eligible"]]
        rows.append(dict(design=source["design"],design_sha256=props["design_sha256"],policy=source["policy"],
                         policy_sha256=p["policies"][source["policy"]],command_m=source["command_m"],
                         pose_sha256=io.digest(endpoint["q_rad"]),pose_origin="archived IK endpoint",
                         affine_torque_only_range_kg=torque_interval(empty,full,caps["requested_torque_nm"],.150),
                         largest_observed_static_pass_kg=max(eligible,default=None),samples=samples))
    return dict(schema="daedalus.encoder_static_payload.v1",sources=dict((SOURCE,src.NOMINAL)),goal_m=encoder.goal(),
                plan_sha256=evidence["plan_sha256"],scenario_payloads_kg=PAYLOADS_KG,caps=caps,rows=rows,
                scope="Reused encoder target and frozen command per design, same fixed posture. Hypothetical point payload "
                      "at TCP, no added fixture geometry. Beam checks only at stated loads. No new commissioning, movement or hardware.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
