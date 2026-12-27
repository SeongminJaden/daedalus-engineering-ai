"""Static design/policy comparison for one geometry-authored cam-follower side standoff."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_drain_handoff as route
from . import embodiment_frozen_cartesian_regression as learned

RIM=("embodiment-frame-tray-rim-handoff-v1.json","2e4ea4b317c7030b3b40d675376c29375b30cf41448d6c9998d284f4226c4ecf")
REG=("embodiment-frozen-cartesian-regression-v1.json","6dc703d21e931ba1eeeef9a97d7c9c96a7e9860401fb56187b072868d9687e0e")
CHAIN=("embodiment-frame-label-drain-handoff-v1.json","e57b82887d93c9f47006819318d6d78ae107c4420c8190fdd6c527545dfbe75f")
LENGTHS=("embodiment-dowel-gauge-retarget-v1.json","4a3cbca8f85693ff867ac88691f7eade4222679a88f7400dc1cb081b20723066")
# Synthetic point on the +X side of a roller whose axle is parallel to the base Z axis.
AXLE_MM=(402,240,145)
RADIUS_MM=15
STANDOFF_MM=8
io,cube,seq=route.io,route.cube,route.seq


def geometry():
    x,y,z=AXLE_MM
    return dict(family="synthetic cam follower side standoff",axle_center_mm=AXLE_MM,axis="+Z",
                roller_radius_mm=RADIUS_MM,standoff_mm=STANDOFF_MM,normal="+X",
                goal_m=[(x+RADIUS_MM+STANDOFF_MM)/1000,y/1000,z/1000])


def choose(rows):
    feasible=[r for r in rows if r["status"]=="static_pass"]
    if not feasible:
        return None
    best=min(feasible,key=lambda r:(r["mass_kg"],r["static"]["error_m"],r["design"],r["policy"]))
    return [best["design"],best["policy"]]


def report():
    src=seq.prior.replay.source
    refs=(RIM,REG,CHAIN,route.DRAIN,route.drain.RELEASE,route.drain.loaded.HEAVY,learned.CUBE,
          cube.d.selector.PAN,learned.SLIDES,cube.pan.prior.curriculum.audit.CARTON,
          cube.pan.prior.curriculum.audit.MODEL,cube.prior.DIRECT,LENGTHS,src.NOMINAL,src.parent.PREP)
    rim,regression,chain,reset,label,heavy,static,pan,slides,carton,frames,direct,lengths,donor,prep=map(io.pinned,refs)
    model=regression["model"]
    phases,state=route.drain.loaded.verified_release(heavy,donor,prep)
    if (state!=label["release"] or not state or phases!=label["commissioning"] or
            io.digest(model["body"])!=model["sha256"] or regression["frozen_baseline_sha256"]!=static["model"]["sha256"] or
            static["model"]["body"]["train_sha256"]!=io.digest([cube.adapter.encode_record(r,cube.adapter.TRAIN_FRAME)
                for r in learned.training(learned.fmt.ROOT)[0]])):
        raise ValueError("Different frozen policy, lessons or loaded release")
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arms={k:geo.section_arm(bc._changed_forearm_length(bc.build_arm(),change),tuple(donor["section_mm"])) for k,change in dowel.LENGTHS}
    hist,train=cube.pan.banks(arms["short"],carton,slides["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=add(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]+
             [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    hist=add(hist,[dict(goal_m=static["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],label["tool_m"])])
    hist=add(hist,[dict(goal_m=chain["registration"]["goal_m"],tool_m=t) for t in (reset["tool_m"],chain["tool_m"])])
    train+=static["additions"]
    if io.digest(hist)!=rim["history_sha256"] or io.digest(train)!=rim["training_sha256"]:
        raise ValueError("Different held-out exclusion bank")
    hist=add(hist,[dict(goal_m=rim["registration"]["geometry"]["goal_m"],tool_m=rim["tool_m"])])
    plan=dict(fixture=geometry(),sources=dict(refs),history_sha256=io.digest(hist),training_sha256=io.digest(train),
              policies=dict(regression=model["sha256"],radial=static["model"]["sha256"]),joint_seed_rad=state["q_rad"],
              short_release_sha256=io.digest(state),loaded_payload_kg=.150,caps=donor["caps"],limits=donor["limits"],
              ik_tolerance_m=.0001,static_goal_tolerance_m=.0001,minimum_training_m=.004,minimum_history_m=.020,
              objective="minimum modeled mass then registered goal error among complete stationary passes")
    seal=io.digest(plan)
    goal=plan["fixture"]["goal_m"]
    frame=frames["evaluation_frame"]
    rot,offset=cube.adapter.frame(frame)
    rows=[]
    for name,arm in arms.items():
        props=geo.properties(arm)
        design,=(r for r in lengths["cases"] if r["length_case"]==name)
        if props["design_sha256"]!=design["design_sha256"]:
            raise ValueError("Unregistered recipient design")
        mass=design["modeled_mass_kg"]
        tool=forward_kinematics(arm,state["q_rad"]).tool_position()
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=plan["minimum_history_m"]
        actions=dict(regression=None,radial=None)
        if gate["admitted"]:
            delta=learned.predict(model,np.subtract(goal,tool))
            actions["regression"]=None if delta is None else (tool+delta).tolist()
            actions["radial"]=cube.adapter.predict(static["model"],1000*(rot.T@(tool-offset)),
                1000*(rot.T@(np.asarray(goal)-offset)),frame)["radial"]
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for policy,cmd in actions.items():
            row=dict(design=name,design_sha256=props["design_sha256"],mass_kg=mass,policy=policy,tool_m=tool.tolist(),
                     admission=gate,command_m=cmd,command_error_m=None,ik=None,static=None,dynamic_outcome=None,
                     status="excluded" if not gate["admitted"] else "abstained")
            if cmd is not None:
                ik=bc.solve_position(arm,cmd,state["q_rad"],plan["ik_tolerance_m"],[4.]*6,70,2700.)
                row.update(ik=ik,status="ik_failed",command_error_m=math.dist(cmd,goal))
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    ep=dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,mass,dict(donor,payload_kg=.150))
                    row.update(static=ep,status="static_pass" if ep["eligible"] else "static_fail")
            rows.append(row)
    return dict(schema="daedalus.cam_follower_policy_design_choice.v1",registration=plan,registration_sha256=seal,
                rows=rows,selected_static=choose(rows),scope="One geometry-authored fixture after both policies were frozen. "
                      "Short arm uses verified loaded joint posture; nominal comparison prescribes the same angles with its own FK. "
                      "Static endpoint comparison, no nominal commissioning, trajectory, contact or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
