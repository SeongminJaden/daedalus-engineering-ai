"""Replay four move durations on frozen development joint knots."""
import json
import math
from functools import cache

import numpy as np
from core.assembly import joint_torques

from . import embodiment_behavior_clone_dynamics as dynamics

bc = dynamics.bc
PARENT = "embodiment-behavior-clone-dynamics-v1.json"
PARENT_SHA = "af4dcbd8491f6e1720c8e406221accf34102f2afdd8c37e2fe937cd2ff44e782"
DURATIONS = (.5, .25, .125, .0625)


def sample_path(arm, q):
    @cache
    def terms(segment, u):
        pos, vel, acc = dynamics.quintic(q[segment], q[segment+1], u, .5)
        gravity = joint_torques(arm,pos,2700.)
        nominal = dynamics.inverse_dynamics(arm,pos,vel,acc,2700.)
        return gravity, nominal-gravity

    def score(dt, divisions):
        sites = [(s,j/divisions) for s in range(3) for j in range(int(s!=0),divisions+1)]
        tau = np.array([g + (.5/dt)**2 * inertial for g,inertial in (terms(*site) for site in sites)])
        if not np.isfinite(tau).all():
            raise ValueError("Nonfinite inverse dynamics")
        i,axis = np.unravel_index(abs(tau).argmax(),tau.shape)
        s,u = sites[i]
        state = dynamics.quintic(q[s],q[s+1],u,dt)
        direct = dynamics.inverse_dynamics(arm,*state,2700.)
        np.testing.assert_allclose(direct,tau[i],rtol=1e-10,atol=1e-10)
        margin = dynamics.LIMIT_NM - abs(float(tau[i,axis]))
        return dict(duration_per_move_s=dt,samples=len(sites),subdivisions_per_move=divisions,
                    margin_nm=margin,torque_pass=margin>=0,over_limit_sample_count=int((abs(tau)>dynamics.LIMIT_NM).any(axis=1).sum()),
                    limiting_joint=arm.actuated_joints()[axis].name,time_s=(s+u)*dt,
                    signed_peak_torque_nm=float(tau[i,axis]))
    return score


def study():
    base = dynamics.load(PARENT,PARENT_SHA)
    src = dynamics.load(dynamics.SOURCE,base["source_sha256"])
    rows=[]
    scorers=[]
    for pair, old in zip(src["pairs"],base["pairs"],strict=True):
        arm = bc._changed_forearm_length(bc.build_arm(),pair["forearm_change_m"])
        if pair["pair_id"] != old["pair_id"] or bc._digest(arm.model_dump(mode="json"))!=pair["design_sha256"]:
            raise ValueError("Changed design or task")
        for name,trial in pair["policies"].items():
            prev=old["policies"][name]
            digest=bc._digest([pair["design_sha256"],pair["task_id"],name,trial["knots"]])
            if digest!=trial["trajectory_sha256"] or digest!=prev["trajectory_sha256"]:
                raise ValueError("Changed joint knots")
            row=dict(pair_id=pair["pair_id"],task_id=pair["task_id"],design_sha256=pair["design_sha256"],
                     forearm_change_m=pair["forearm_change_m"], policy=name,trajectory_sha256=digest,
                     upstream_pass=trial["passes"], durations=[])
            rows.append(row)
            if not trial["passes"]:
                scorers.append(None)
                continue
            q=np.array([k["q_rad"] for k in trial["knots"]])
            score=sample_path(arm,q)
            scorers.append(score)
            for dt in DURATIONS:
                r=score(dt,24)
                r.update(travel_pass=all(j["travel_margin_rad"]>=0 for j in prev["joints"]),
                         peak_speed_rad_s=prev["peak_speed_rad_s"]*(.5/dt),
                         peak_acceleration_rad_s2=prev["peak_acceleration_rad_s2"]*(.5/dt)**2)
                r["passes"]=r["torque_pass"] and r["travel_pass"]
                row["durations"].append(r)
            if not math.isclose(row["durations"][0]["margin_nm"],prev["minimum_torque_margin_nm"],abs_tol=1e-10):
                raise ValueError("Baseline torque margin changed")
    summary=[]
    first=None
    for i,dt in enumerate(DURATIONS):
        cases=[r["durations"][i] for r in rows if r["upstream_pass"]]
        failed=sum(not r["torque_pass"] for r in cases)
        if failed and first is None:
            first=dt
        summary.append(dict(duration_per_move_s=dt,assessed=len(cases),upstream_failures=len(rows)-len(cases),
                            passed=sum(r["passes"] for r in cases),torque_failures=failed,
                            worst_margin_nm=min((r["margin_nm"] for r in cases),default=None)))
    checked_duration = first if first is not None else DURATIONS[-1]
    for row,score in zip(rows,scorers,strict=True):
        if score is not None:
            fine=score(checked_duration,48)
            coarse=row["durations"][DURATIONS.index(checked_duration)]
            fine["margin_change_nm"]=fine["margin_nm"]-coarse["margin_nm"]
            fine["verdict_changed"]=fine["torque_pass"]!=coarse["torque_pass"]
            row["density_check"]=fine
    return bc.seal(dict(schema="daedalus.bc_timing.v1",baseline_file_sha256=PARENT_SHA,
                        source_file_sha256=base["source_sha256"],checkpoint_sha256=src["checkpoint_sha256"],
                        teacher_sha256=src["teacher_sha256"],split="development",torque_limit_nm=dynamics.LIMIT_NM,
                        rows=rows,summary=summary,first_sampled_failure_duration_s=first,
                        density_check_reason="first_failure" if first is not None else "shortest_no_coarse_failures",
                        scope="Same three joint moves, zero endpoint velocity and acceleration. At fixed path "
                        "phase gravity is constant and frictionless inertial and velocity terms scale as inverse "
                        "duration squared. Direct inverse dynamics verifies every limiting witness. Fine grid "
                        "includes every coarse phase. Sampled torque decisions exclude inter-sample guarantees "
                        "and closed-loop performance."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
