"""Resolve the archived 2.5 s miss into signed Cartesian residuals at a fixed deadline."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from . import embodiment_sequential_detour_quadruple as previous

SOURCE_SHA = "cbef4a18f91c448bd66fccb387da539e0fba15f2dd5cb26194925802a2f623e4"
SOURCE_PATH = previous.SOURCE_PATH.with_name("embodiment-sequential-detour-quadruple-v1.json")


def audit():
    replay=previous.parent.prior
    archive=replay.DYNAMICS.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    if replay.ticks.parent.digest(arm.model_dump(mode="json"))!=archive["identities"]["plant"]:
        raise ValueError("Plant identity mismatch")
    row=archive["rows"][0]
    trace=row["run"]["trace"]
    goal=np.array(row["goal_m"])
    command=np.array(row["frozen_policy_command"]["command_m"])
    knots=np.array(row["reference_knots"])
    if row["periods"]!=[16,24,40] or len(trace)!=81 or trace[80]["command"] is not None:
        raise ValueError("Unexpected duration or terminal command")
    def fk(q):
        return forward_kinematics(arm,q).tool_position()
    ref_end=fk(knots[-1])
    window=[]
    for tick in range(76,81):
        saved=trace[tick]
        ref,vref,aref=replay.SCHEDULE.parent.beam.tracking.prior.state(
            knots[-2],knots[-1],(tick-40)/40,40/32)
        q,v=np.array(saved["q_rad"]),np.array(saved["qd_rad_s"])
        if not np.array_equal(ref,saved["reference_q_rad"]) or saved["time_s"]!=tick/32:
            raise ValueError("Reference clock mismatch")
        actual=fk(q)
        residuals=dict(command_minus_goal=command-goal,endpoint_minus_command=ref_end-command,
                       reference_minus_endpoint=fk(ref)-ref_end,achieved_minus_reference=actual-fk(ref))
        total=actual-goal
        error=float(np.linalg.norm(total))
        if not np.allclose(sum(residuals.values()),total,rtol=0,atol=1e-14) or abs(error-saved["task_error_m"])>1e-14:
            raise ValueError("Residual closure mismatch")
        jac=position_jacobian(arm,q)
        velocity=jac@v
        control=None
        if saved["command"] is not None:
            desired=aref+36*(ref-q)+12*(vref-v)
            requested=replay.SCHEDULE.servo.requested_torque(arm,q,v,desired)
            if not np.array_equal(requested,saved["command"]["requested_nm"]):
                raise ValueError("Saved command disagrees with controller")
            control=dict(requested_nm=requested.tolist(),clipped_joints=saved["command"]["clipped_joints"])
        window.append(dict(tick=tick,time_s=tick/32,goal_error_m=error,total_xyz_m=total.tolist(),
                           components={k:dict(xyz_m=x.tolist(),norm_m=float(np.linalg.norm(x)),
                                              projected_m=float(x@total/error)) for k,x in residuals.items()},
                           joint_error_rad=(q-ref).tolist(),joint_velocity_rad_s=v.tolist(),
                           reference_joint_velocity_rad_s=vref.tolist(),tcp_velocity_m_s=velocity.tolist(),
                           instantaneous_error_rate_m_s=float(velocity@total/error),control=control))
    return dict(schema="daedalus.detour_terminal_residual.v1",source_sha256=SOURCE_SHA,
                route=archive["route"],identities=archive["identities"],first_goal_m=goal.tolist(),
                goal_limit_m=archive["original_protocol"]["goal_limit_m"],deadline_s=2.5,
                source_clock_checks=archive["first_goal_clock_checks"],original_deadline_s=.625,
                relaxed_first_leg_status=row["status"],second_leg_status=archive["rows"][1]["status"],
                controller_hz=32,plant_hz=256,window=window)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
