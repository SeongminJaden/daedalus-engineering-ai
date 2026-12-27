"""Screen encoder endpoint feasibility for two drives under a pre-existing sensor calibration."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_axis_scale_policy_adaptation as adapter
from . import embodiment_ak70_drain_transfer as transfer

drive,enc=transfer.drive,transfer.enc
CAL=("embodiment-axis-scale-policy-adaptation-v1.json",
     "77ee8eab1e7052e4223e0b7671ab21a0b1ce9098180c64011abd57a04b95c879")


def evaluate_command(arm,stock,props,state,goal,tool,delta,identity,donor):
    row=dict(status="abstained",command_m=None,command_error_m=None,ik=None,endpoint=None,dynamic_outcome=None)
    if delta is None:
        return row
    cmd=(tool+np.asarray(delta)).tolist()
    dowel=enc.cam.seq.prior.static.dowel
    ik=dowel.sim.source.radial.bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
    row.update(command_m=cmd,command_error_m=math.dist(cmd,goal),ik=ik,status="ik_failed")
    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
        ep=dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,identity["mass_kg"],dict(donor,payload_kg=drive.MASS))
        row.update(endpoint=ep,status="static_pass" if ep["eligible"] else "static_failed")
    return row


def report():
    io=enc.io
    src=enc.cam.seq.prior.replay.source
    refs=(CAL,adapter.REGRESSION,transfer.AK70,drive.controls.CONTROL,src.NOMINAL)
    calibration,reg,ak70,ak80,donor=map(io.pinned,refs)
    train,groups,radial=adapter.regression.training(adapter.fmt.ROOT)
    kernel=reg["model"]
    model=calibration["models"]["sensor_scale_xyz"]
    frame=adapter.PLAN["evaluation_frame"]
    scales=adapter.PLAN["sensor_scale_xyz"]
    if (model["body"]["train_rows"]!=io.digest(train) or model["body"]["training_groups"]!=groups or
            kernel["body"]["train_sha256"]!=io.digest(train) or io.digest(adapter.PLAN)!=calibration["plan_sha256"]):
        raise ValueError("Changed calibration or parents")
    state70=transfer.release(ak70)
    p80,state80,_=drive.controls.inputs(ak80)
    p=ak70["plan"]
    if (any(p[k]!=p80[k] for k in ("goal_m","section_mm","caps","limits","policy_sha256","payload_kg","reset"))
            or p["policy_sha256"]!=radial["sha256"]):
        raise ValueError("Different baseline protocol")
    plan=dict(sources=dict(refs),calibration_sha256=model["sha256"],policies=[radial["sha256"],kernel["sha256"]],
              scales=scales,frame=frame,goal_m=p["goal_m"],caps=p["caps"],limits=p["limits"],payload_kg=p["payload_kg"],
              static_position_tolerance_m=.0001,release_sha256=[io.digest(state70),io.digest(state80)],
              scope="Known base tool origin. One noiseless local scale distortion on the relative displacement; both policies "
                    "share observations and all stationary gates. Reused encoder, no fitting or dynamic label transfer.")
    seal=io.digest(plan)
    dowel=enc.cam.seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    props=geo.properties(arm)
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases={}
    for name,source,state in (("ak70",ak70,state70),("ak80",ak80,state80)):
        ident=source["plan"]["design"]
        tool=forward_kinematics(arm,state["q_rad"]).tool_position()
        goal=p["goal_m"]
        if (ident["arm_sha256"]!=props["design_sha256"] or tool.tolist()!=source["tool_m"]
                or not source["admission"]["admitted"] or not source["start_static"]["eligible"]):
            raise ValueError("Invalid achieved model state or source admission")
        gaps={key:min(math.dist(vec,r[key]) for r in train) for key,vec in
              (("goal_m",goal),("delta_m",np.subtract(goal,tool)))}
        if min(gaps.values())<adapter.PLAN["min_gap_m"]:
            raise ValueError("Encoder request overlaps calibration examples")
        obs=adapter.local_observation(dict(goal_m=goal,tool_m=tool.tolist()),frame,scales)
        commands=adapter.commands(obs,model,radial,kernel)
        results={k:evaluate_command(arm,stock,props,state,goal,tool,cmd,ident,donor) for k,cmd in commands.items()}
        cases[name]=dict(design=ident,start_sha256=io.digest(state),hold_trace=source["commissioning"]["hold"]["run"]["trace_sha256"],
                         tool_m=tool.tolist(),admission=source["admission"],train_gaps_m=gaps,observation_local_m=obs.tolist(),
                         observed_original_radial=dict(command_m=source["command_m"],status=source["status"],
                                                       trace_sha256=source["run"]["trace_sha256"]),rows=results)
    return dict(schema="daedalus.encoder_drive_axis_scale.v1",plan=plan,plan_sha256=seal,cases=cases)


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
