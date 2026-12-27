"""One fixed east-rim standoff following the loaded label-roll and drain-collar points."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_drain_handoff as previous

SOURCE=("embodiment-frame-label-drain-handoff-v1.json","e57b82887d93c9f47006819318d6d78ae107c4420c8190fdd6c527545dfbe75f")
cube,seq,io=previous.cube,previous.seq,previous.io
HALF_WIDTH_MM=60
RIM_HEIGHT_MM=50
STANDOFF_MM=15


def geometry():
    x,y,z=previous.drain.FOOT_MM
    return dict(family="synthetic coolant tray east rim midpoint",frame="robot base",
                collar_mount_mm=[x,y,z],east_rim_x_offset_mm=HALF_WIDTH_MM,
                rim_height_mm=RIM_HEIGHT_MM,vertical_standoff_mm=STANDOFF_MM,
                goal_m=[(x+HALF_WIDTH_MM)/1000,y/1000,(z+RIM_HEIGHT_MM+STANDOFF_MM)/1000])


def terminal(prefix,label):
    if prefix["status"]!="passed":
        return None
    label_end=previous.achieved(label)
    start=prefix["start"]
    run=prefix["run"]
    end=prefix["qualified_end"]
    if (not label_end or start!=label_end or prefix["registration"]["predecessor_trace"]!=label["run"]["trace_sha256"]
            or io.digest(run["trace"])!=run["trace_sha256"] or not all(prefix["checks"].values())
            or run["trace"][-1]["tick"]!=64 or set(end or {})!=set(start)
            or any(run["trace"][0][k]!=v for k,v in start.items())
            or any(run["trace"][-1][k]!=v for k,v in end.items())):
        raise ValueError("Invalid drain handoff")
    return end


def report():
    src=seq.prior.replay.source
    refs=(SOURCE,previous.DRAIN,previous.drain.RELEASE,previous.drain.loaded.timed.prior.prior.replay.SOURCE,
          cube.d.selector.PAN,cube.pan.prior.ADAPTED,cube.pan.prior.curriculum.audit.CARTON,
          cube.pan.prior.curriculum.audit.MODEL,cube.prior.DIRECT,src.NOMINAL,src.parent.PREP)
    prefix,reset,label,static,pan,slides,carton,frame_doc,direct,donor,prep=map(io.pinned,refs)
    pp=prefix["registration"]
    if (io.digest(pp)!=prefix["registration_sha256"] or any(pp["sources"].get(n)!=h for n,h in refs[1:]) or
            pp["design"]!=donor["identity"] or pp["model_sha256"]!=static["model"]["sha256"]
            or pp["payload_kg"]!=.15 or pp["rates_hz"]!=[32,256] or pp["limits"]!=prep["limits"]
            or pp["caps"]!=donor["caps"]):
        raise ValueError("Different prefix, model or physical limits")
    state=terminal(prefix,label)
    reg=dict(sources=dict(refs),geometry=geometry(),model_sha256=pp["model_sha256"],design=pp["design"],
             start_sha256=io.digest(state) if state else None,drain_trace=prefix["run"]["trace_sha256"] if state else None,
             label_trace=pp["predecessor_trace"],payload_kg=.150,ticks=64,rates_hz=[32,256],
             caps=pp["caps"],limits=pp["limits"],minimum_history_m=.020,minimum_training_m=.004,maximum_runs=1)
    out=dict(schema="daedalus.frame_tray_rim_handoff.v1",registration=reg,registration_sha256=io.digest(reg),
             status="blocked_predecessor",start=state,admission=None,actions=None,ik=None,start_static=None,
             target_static=None,run=None,checks=None,qualified_end=None,scope="One predeclared synthetic point on the "
             "same tray family after two simulated movements. No sensor, contact, fluid, inspection result or hardware.")
    if state is None:
        return out
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"]:
        raise ValueError("Different plant")
    hist,train=cube.pan.banks(arm,carton,slides["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=add(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]+
             [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    hist=add(hist,[dict(goal_m=static["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],label["tool_m"])])
    train+=static["additions"]
    if io.digest(hist)!=pp["history_control"] or io.digest(train)!=pp["training_control"]:
        raise ValueError("Different prior history or training")
    hist=add(hist,[dict(goal_m=pp["goal_m"],tool_m=t) for t in (reset["tool_m"],prefix["tool_m"])])
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    goal=reg["geometry"]["goal_m"]
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["minimum_history_m"]
    out.update(status="excluded",admission=gate,tool_m=tool.tolist(),history_sha256=io.digest(hist),
               training_sha256=io.digest(train),request_length_m=math.dist(goal,tool))
    if not gate["admitted"]:
        return out
    frame=frame_doc["evaluation_frame"]
    rot,off=cube.adapter.frame(frame)
    actions=cube.adapter.predict(static["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.asarray(goal)-off)),frame)
    cmd=actions["radial"]
    out.update(actions=actions,status="abstained")
    if cmd is None:
        return out
    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
    out.update(ik=ik,status="ik_failed")
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return out
    target=ik["retarget_q_rad"]
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    for key,q,pt in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
        out[key]=dowel.endpoint(arm,props,stock,q,pt,donor["identity"]["mass_kg"],dict(donor,payload_kg=.150))
    if not all(out[k]["eligible"] for k in ("start_static","target_static")):
        out["status"]="withheld_static"
        return out
    run=previous.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,64,reg["design"]["inertia_kg_m2"],prep,mass=.150)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items())
            or (run["checks"]["completed"] and (trace[-1]["tick"]!=64 or not np.allclose(trace[-1]["reference_q_rad"],target,atol=1e-14,rtol=0)))):
        raise ValueError("Discontinuous successor")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=out["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(checks)!=set(prefix["checks"]):
        raise ValueError("Changed checks")
    passed=all(checks.values())
    out.update(run=run,checks=checks,status="passed" if passed else "failed",
               qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
