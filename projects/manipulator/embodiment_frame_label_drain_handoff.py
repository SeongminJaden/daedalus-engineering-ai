"""Query the registered drain collar from the actual 150 g label-roll terminal state."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_drain_collar_transfer as drain

DRAIN=("embodiment-frame-drain-collar-transfer-v1.json","674d3b07adb0ca7f805b2ea304edfb3f2567f2439239ebee65c3b215da8dde03")
cube,seq,io=drain.cube,drain.seq,drain.io


def achieved(label):
    if label["status"]!="passed":
        return None
    run=label["run"]
    trace=run["trace"]
    end=label["qualified_end"]
    if (not all(label["checks"].values()) or not end or set(end)!=set(label["release"]) or
            io.digest(trace)!=run["trace_sha256"] or trace[-1]["tick"]!=64 or
            any(trace[0][k]!=v for k,v in label["release"].items()) or
            any(trace[-1][k]!=v for k,v in end.items())):
        raise ValueError("Invalid label-roll handoff")
    return end


def report():
    src=seq.prior.replay.source
    refs=(DRAIN,drain.RELEASE,drain.loaded.timed.prior.prior.replay.SOURCE,cube.d.selector.PAN,cube.pan.prior.ADAPTED,
          cube.pan.prior.curriculum.audit.CARTON,cube.pan.prior.curriculum.audit.MODEL,cube.prior.DIRECT,src.NOMINAL,src.parent.PREP)
    reset,label,static,pan,slides,carton,frame_doc,direct,donor,prep=map(io.pinned,refs)
    p=reset["registration"]
    if (io.digest(p)!=reset["registration_sha256"] or any(p["sources"].get(n)!=h for n,h in refs[1:]) or
            p["model_sha256"]!=static["model"]["sha256"] or p["model_sha256"]!=label["plan"]["model"] or
            p["design"]!=donor["identity"] or p["caps"]!=label["plan"]["caps"] or p["limits"]!=prep["limits"]
            or p["payload_kg"]!=label["plan"]["payload_kg"] or p["payload_kg"]!=.150 or p["ticks"]!=64 or
            p["rates_hz"]!=[32,256] or set(label["checks"] or {})!=set(reset["checks"]) and label["status"]=="passed"):
        raise ValueError("Different registered task, model or controls")
    state=achieved(label)
    goal=p["geometry"]["goal_m"]
    reg=dict(sources=dict(refs),predecessor_trace=label["run"]["trace_sha256"] if state else None,
             start_sha256=io.digest(state) if state else None,original_release_sha256=p["release_sha256"],
             goal_m=goal,history_control=p["history_sha256"],training_control=p["training_sha256"],
             design=p["design"],model_sha256=p["model_sha256"],payload_kg=.150,rates_hz=[32,256],ticks=64,
             caps=p["caps"],limits=p["limits"],rule="Reuse registered goal; exclude prior drain request displacement")
    out=dict(schema="daedalus.label_drain_handoff.v1",registration=reg,registration_sha256=io.digest(reg),
             start=state,status="blocked_predecessor",admission=None,actions=None,ik=None,start_static=None,
             target_static=None,run=None,checks=None,qualified_end=None,reset_control_trace=reset["run"]["trace_sha256"],
             scope="Two reused synthetic point tasks, continuous joint state and reference across the handoff. "
                   "No physical inspection, contact, return or hardware validation.")
    if state is None:
        return out
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"]:
        raise ValueError("Changed geometry")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    hist,train=cube.pan.banks(arm,carton,slides["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=add(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]+
             [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    hist=add(hist,[dict(goal_m=static["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],label["tool_m"])])
    train=train+static["additions"]
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Different exclusion bank")
    hist=[hist[0],list(hist[1])+[tuple(np.subtract(goal,reset["tool_m"]))]]
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=p["historical_min_m"]
    out.update(status="excluded",admission=gate,tool_m=tool.tolist(),request_length_m=math.dist(goal,tool))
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
    run=drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,64,p["design"]["inertia_kg_m2"],prep,mass=.150)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items()) or
            (run["checks"]["completed"] and (trace[-1]["tick"]!=64 or not np.allclose(trace[-1]["reference_q_rad"],target,atol=1e-14,rtol=0)))):
        raise ValueError("Invalid successor continuity")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
    checks.update(mass=out["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=set(reset["checks"]):
        raise ValueError("Changed task checks")
    passed=all(checks.values())
    out.update(run=run,checks=checks,status="passed" if passed else "failed",
               qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return out


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
