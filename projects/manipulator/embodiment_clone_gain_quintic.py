"""Prescribed motion loads at exact archived policy/teacher endpoints and their request seeds."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_clone_gain_static_choice as static
from .embodiment_demo_pose_dynamics import state

STATIC_SHA = "959686a5f2fa50ecab39a33ae58593745bc5471c22c68d42aec6f2be9ae59928"
DURATION_S = .25
FRACTIONS = tuple(i/8 for i in range(9))
METRICS = ("peak_abs_required_nm","peak_root_stress_pa","peak_tip_displacement_m")


def trajectory(arm, section, seed, end, goal):
    q0,q1=np.asarray(seed),np.asarray(end["q_rad"])
    if static.source.panel.prior._digest(q1.tolist())!=end["q_sha256"]:
        raise ValueError("Endpoint joint digest mismatch")
    samples=[]
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    for u in FRACTIONS:
        q,v,a=state(q0,q1,u,DURATION_S)
        if not arm.within_limits(q,tol=0.):
            raise ValueError("Joint travel mismatch")
        tau=inverse_dynamics(arm,q,v,a,2700.)
        beam=static.beam.response(arm,section,(q,v,a),0.,tau,elbow)
        samples.append(dict(fraction=u,time_s=DURATION_S*u,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                            qdd_rad_s2=a.tolist(),required_nm=tau.tolist(),peak_abs_required_nm=float(max(abs(tau))),
                            peak_root_stress_pa=beam["peak_stress_pa"],peak_tip_displacement_m=beam["tip_displacement_m"],
                            elbow_projection_error_nm=beam["elbow_projection_error_nm"]))
    last=samples[-1]
    error=math.dist(forward_kinematics(arm,q1).tool_position(),goal)
    if (not math.isclose(error,end["goal_error_m"],abs_tol=1e-13,rel_tol=0.) or
            not np.allclose(last["required_nm"],end["signed_holding_nm"],atol=1e-9,rtol=0.) or
            any(not math.isclose(last[k],end[k],rel_tol=1e-10,abs_tol=1e-15) for k in METRICS[1:])):
        raise ValueError("Terminal static parity failure")
    return dict(seed_q_rad=q0.tolist(),endpoint_q_sha256=end["q_sha256"],terminal_error_m=error,
                samples=samples,**{k:max(s[k] for s in samples) for k in METRICS})


def study(static_path, policy_path):
    raw=Path(static_path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=STATIC_SHA:
        raise ValueError("Static report hash mismatch")
    base=json.loads(raw)
    policy=static.load(policy_path)
    if base["source_sha256"]!=static.SOURCE_SHA or base["adapter_sha256"]!=policy["adapter_sha256"]:
        raise ValueError("Different policy lineage")
    lookup={r["source_row_id"]: r for r in policy["rows"]}
    limits=base["limits"]
    arms={n:static.source.panel.prior._changed_forearm_length(static.source.panel.prior.build_arm(),d)
          for n,d in static.source.stations.DESIGNS}
    result=[]
    for option in base["options"]:
        arm=arms[option["design"]]
        section=static.beam.section(arm)
        if section!=option["section"] or static.source.panel.prior._digest(arm.model_dump(mode="json"))!=option["design_sha256"]:
            raise ValueError("Section or design mismatch")
        rows=[]
        for row in option["rows"]:
            origin=lookup[row["source_row_id"]]
            method=option["method"]
            src=origin[method]
            if (row["request_sha256"]!=origin["request"]["request_sha256"] or row["goal_m"]!=origin["request"]["goal_xyz"]
                or origin["design_sha256"]!=option["design_sha256"] or
                (src is not None and src["q_rad"] is not None)!=(row["mechanics"] is not None)):
                raise ValueError("Unmatched source command")
            seed=origin["seed_q_rad"]
            if forward_kinematics(arm,seed).tool_position().tolist()!=origin["request"]["tool_xyz"]:
                raise ValueError("Seed FK mismatch")
            motion=None
            if row["mechanics"] is not None:
                if src["q_rad"]!=row["mechanics"]["q_rad"]:
                    raise ValueError("Policy endpoint mismatch")
                motion=trajectory(arm,section,seed,row["mechanics"],row["goal_m"])
            rows.append(dict(source_row_id=row["source_row_id"],request_sha256=row["request_sha256"],
                             source_status=row["source_status"],goal_m=row["goal_m"],motion=motion))
        assessed=[r["motion"] for r in rows if r["motion"] is not None]
        peaks={k:max((m[k] for m in assessed),default=None) for k in METRICS}
        caps=[limits[k] for k in static.METRICS]
        passes=sum(m["terminal_error_m"]<=limits["max_error_m"] for m in assessed)
        checks={k:None if peaks[k] is None else peaks[k]<=cap for k,cap in zip(METRICS,caps,strict=True)}
        eligible=passes>=limits["min_goal_passes"] and all(checks.values())
        result.append(dict(**{k:option[k] for k in ("design","anchor","group","method","design_sha256")},
                           rows=rows,goals_within_tolerance=passes,static_status=option["status"],sampled_checks=checks,
                           meets_sampled_scenario=eligible,**peaks))
    return dict(schema="daedalus.clone_gain_quintic.v1",static_source_sha256=STATIC_SHA,
                policy_source_sha256=static.SOURCE_SHA,adapter_sha256=base["adapter_sha256"],
                checkpoint_sha256=base["checkpoint_sha256"],split=base["split"],sources=base["sources"],
                duration_s=DURATION_S,fractions=FRACTIONS,limits=dict(min_goal_passes=limits["min_goal_passes"],
                max_error_m=limits["max_error_m"],**dict(zip(METRICS,[limits[k] for k in static.METRICS],strict=True))),
                options=result,hardware_feasibility="unassessed")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("static_report")
    parser.add_argument("policy_report")
    a=parser.parse_args()
    print(json.dumps(study(a.static_report,a.policy_report),sort_keys=True,indent=2,allow_nan=False))
