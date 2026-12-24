"""Local position-preserving gravity-demand optimization at one short-arm detour pose."""
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_detour_short_loaded as short

SOURCE = short.gravity.SOURCE.with_name("embodiment-detour-short-loaded-v1.json")
SHA = "ea8d32d0f41f074aed4a588db603045fcbc5d873349abaed9386e2ace29305da"
STEPS = (.16,.08,.04)
ITERATIONS = 8
POSITION_TOL_M = 1e-8


def project(arm, q, target):
    """Minimum-norm Newton corrections on translation alone, bounded to eight steps."""
    q=q.copy()
    for i in range(9):
        if not arm.within_limits(q,tol=0.):
            return q,i,"joint_limit"
        diff=target-forward_kinematics(arm,q).tool_position()
        if np.linalg.norm(diff)<=POSITION_TOL_M:
            return q,i,"projected"
        if i==8:
            break
        J=position_jacobian(arm,q)
        if np.linalg.matrix_rank(J)<3:
            return q,i,"rank_deficient"
        q+=np.linalg.lstsq(J,diff,rcond=None)[0]
    return q,i,"projection_budget"


def audit():
    loaded=short.loaded
    report=loaded.replay.DYNAMICS.paired.bundle.pinned(SOURCE,SHA)
    arm,_,_,_=short.sources()
    if loaded.digest(arm.model_dump(mode="json"))!=report["design_sha256"] or report["payload_kg"]!=.125:
        raise ValueError("Incorrect short-arm load or geometry")
    limits=dict(torque_nm=report["limits"]["torque_cap_nm"],stress_pa=report["limits"]["stress_limit_pa"],
                displacement_m=report["limits"]["displacement_limit_m"])
    beam=loaded.replay.SCHEDULE.parent.beam.beam
    props=beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    def evaluate(q):
        result=short.gravity.static_at(arm,props,elbow,q,report["payload_kg"])
        ratios={k:result[k]/limit for k,limit in limits.items()}
        return dict(**result,ratios=ratios,objective=max(ratios.values()))

    roster={}
    for phase in report["stages"]:
        for row in phase["run"]["trace"]:
            tick=round(phase["start_s"]*32)+row["tick"]
            if tick in roster:
                if row["q_rad"]!=roster[tick]["q_rad"]:
                    raise ValueError("Discontinuous shared boundary")
                continue
            state=evaluate(np.array(row["q_rad"]))
            roster[tick]=dict(tick=tick,phase=phase["stage"],phase_tick=row["tick"],q_rad=row["q_rad"],stress_pa=state["stress_pa"])
    worst=max(roster.values(),key=lambda s:s["stress_pa"])
    q=np.array(worst["q_rad"])
    target=forward_kinematics(arm,q).tool_position()
    measure=short.schedule.stock_evaluator(arm)
    def witness(q):
        pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        xyz=forward_kinematics(arm,q).tool_position()
        return dict(q_rad=q.tolist(),tcp_m=xyz.tolist(),error_m=float(np.linalg.norm(xyz-target)),
                    pairs=pairs,clear=all(p["status"]=="positive_gap" for p in pairs),**evaluate(q))
    initial=current=witness(q)
    attempts=[]
    status="iteration_budget"
    for i in range(ITERATIONS):
        J=position_jacobian(arm,q)
        if np.linalg.matrix_rank(J)<3:
            status="rank_deficient"
            break
        h=1e-5
        grad=np.array([(evaluate(q+h*e)["objective"]-evaluate(q-h*e)["objective"])/(2*h) for e in np.eye(arm.dof)])
        direction=-(np.eye(arm.dof)-np.linalg.pinv(J)@J)@grad
        norm=np.linalg.norm(direction)
        if norm<1e-9:
            status="stationary_tangent"
            break
        for step in STEPS:
            trial,n,why=project(arm,q+step*direction/norm,target)
            attempt=dict(iteration=i+1,step_rad=step,projection_steps=n,projection=why,q_rad=trial.tolist(),accepted=False)
            attempts.append(attempt)
            if why!="projected":
                continue
            candidate=witness(trial)
            attempt["witness"]=candidate
            if candidate["clear"] and candidate["objective"]<current["objective"]-1e-10:
                q,current=trial,candidate
                attempt["accepted"]=True
                break
        else:
            status="no_clear_decrease"
            break
    return dict(schema="daedalus.detour_posture.v1",source_sha256=SHA,
                **{k:report[k] for k in ("route","design_sha256","policy_sha256","reference_sha256","payload_kg","tcp_offset_m")},
                limits=limits,step_norms_rad=STEPS,iteration_cap=ITERATIONS,position_tolerance_m=POSITION_TOL_M,
                gravity_stress_roster=list(roster.values()),selected_tick=worst["tick"],target_m=target.tolist(),
                original=initial,trials=attempts,final=current,status=status,
                passes_static_screen=current["clear"] and current["objective"]<=1.)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
