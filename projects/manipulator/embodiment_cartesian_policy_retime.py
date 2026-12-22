"""Sampled torque-limited uniform retiming of fixed teacher and clone waypoint paths."""
import json
import math

import numpy as np
from physics.dynamics.equations import gravity_torques, inverse_dynamics

from . import embodiment_cartesian_policy_transfer as policy
from .embodiment_development_policy_capacity import interval

SOURCE = ("embodiment-cartesian-policy-transfer-v1.json",
          "b4285f56918bb06cc13c645f2f81832b7f9397a1a9e8a56fda293be548da0c63")
INTERVALS = 20


def assess(arm, trial, protocol):
    lower, upper, witness = 0., math.inf, None
    rows = trial["rows"]
    missing = []
    density = protocol["density_kg_m3"]
    limits = protocol["limits_nm"]
    peak_one = 0.
    for i,(start,end) in enumerate(zip(rows,rows[1:])):
        if not (start["passes"] and end["passes"]):
            missing.append(i)
            continue
        a,b = [np.asarray(r["retained_q_rad"]) for r in (start,end)]
        for sample in range(INTERVALS+1):
            q,v,acc = policy.segments.quintic(a,b,sample/INTERVALS,1.)
            g = gravity_torques(arm,q,density)
            tau = inverse_dynamics(arm,q,v,acc,density)
            peak_one = max(peak_one,float(max(abs(tau))))
            for j, limit in enumerate(limits):
                bounds = interval(float(g[j]),float(tau[j]-g[j]),limit)
                if bounds is None:
                    return dict(status="no_positive_feasible_scale", minimum_common_segment_s=None,
                                segment=i, sample=sample, joint=j)
                lower = max(lower,bounds[0])
                if bounds[1] < upper:
                    upper = bounds[1]
                    witness = (i,sample,j)
    if missing:
        return dict(status="missing_waypoint", minimum_common_segment_s=None, unassessed_segments=missing,
                    knot_statuses=[r["ik"]["position_status"] for r in rows])
    if upper<=0 or lower>upper:
        return dict(status="no_positive_feasible_scale", minimum_common_segment_s=None)
    if witness is None:
        return dict(status="no_sampled_lower_duration_bound", minimum_common_segment_s=None)
    dt = 1/math.sqrt(upper)
    i,sample,j = witness
    a,b = [np.asarray(r["retained_q_rad"]) for r in rows[i:i+2]]
    def direct(seconds):
        q,v,acc = policy.segments.quintic(a,b,sample/INTERVALS,seconds)
        return float(inverse_dynamics(arm,q,v,acc,density)[j])
    at, shorter = direct(dt), direct(dt*.99)
    if abs(abs(at)-limits[j])>1e-8 or abs(shorter)<=limits[j]:
        raise ValueError("Independent inverse-dynamics boundary replay failed")
    return dict(status="bounded", minimum_common_segment_s=dt, minimum_route_s=dt*(len(rows)-1),
                maximum_common_segment_s=1/math.sqrt(lower) if lower>0 else None,
                peak_at_one_second_nm=peak_one, passes_one_second=lower<=1<=upper,
                witness=dict(segment=i,sample=sample,joint=arm.actuated_joints()[j].name,
                             boundary_signed_nm=at,one_percent_shorter_signed_nm=shorter))


def study():
    src = policy.segments.load(*SOURCE)
    results = []
    for r in src["records"]:
        bc = policy.learned.bc
        arm = bc._changed_forearm_length(bc.build_arm(),r["forearm_delta_m"])
        if bc._digest(arm.model_dump(mode="json")) != r["design_sha256"] or src["protocol"]["payload_kg"] != 0:
            raise ValueError("Unexpected arm or payload")
        results.append({**{k:v for k,v in r.items() if k!="policies"},
                        "policies":{p:assess(arm,t,src["protocol"]) for p,t in r["policies"].items()}})
    return dict(schema="daedalus.cartesian_policy_retime.v1",source_sha256=SOURCE[1],
                checkpoint_sha256=src["checkpoint_sha256"],teacher_sha256=src["teacher_sha256"],
                samples_per_segment=INTERVALS+1, output_limits_nm=src["protocol"]["limits_nm"],results=results,
                scope="Prescribed unloaded rest-to-rest quintics between accepted sites; initial approach excluded. "
                      "One duration shared by all segments. On the fixed normalized grid, tau(T)=g+(tau(1)-g)/T^2. "
                      "Rigid open-loop inverse dynamics with no friction; no closed-loop, speed, thermal, collision "
                      "or continuous-time feasibility assessment. Previously evaluated synthetic families.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
