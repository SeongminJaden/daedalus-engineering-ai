"""Fixed synthetic coolant-tray drain collar witness from a verified 150 g release."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_roll_loaded_commission as loaded

cube,seq,io=loaded.cube,loaded.seq,loaded.io
RELEASE=("embodiment-frame-label-roll-loaded-commission-v1.json","a29300c3a6f29799a3dde44d221f52e8683363bdb18df167bd720ffff5c457d5")
# Fixed mounting face center and normal direction, in robot-base coordinates.
FOOT_MM=(375,110,100)
COLLAR_MM,STANDOFF_MM=30,15


def geometry():
    x,y,z=FOOT_MM
    return dict(family="coolant tray drain collar standoff",frame="robot base",mount_center_mm=FOOT_MM,
                collar_height_mm=COLLAR_MM,standoff_mm=STANDOFF_MM,goal_m=[x/1000,y/1000,(z+COLLAR_MM+STANDOFF_MM)/1000])


def report():
    src=seq.prior.replay.source
    refs=(RELEASE,loaded.HEAVY,loaded.timed.prior.prior.replay.SOURCE,cube.d.selector.PAN,cube.pan.prior.ADAPTED,
          cube.pan.prior.curriculum.audit.CARTON,cube.pan.prior.curriculum.audit.MODEL,cube.prior.DIRECT,src.NOMINAL,src.parent.PREP)
    release,heavy,static,pan,slides,carton,frame_doc,direct,donor,prep=map(io.pinned,refs)
    phases,state=loaded.verified_release(heavy,donor,prep)
    if (not state or phases!=release["commissioning"] or state!=release["release"] or
            io.digest(release["plan"])!=release["plan_sha256"] or io.digest(state)!=release["plan"]["release_sha256"]
            or any(release["plan"]["sources"].get(n)!=h for n,h in refs[1:]) or
            static["model"]["sha256"]!=release["plan"]["model"]):
        raise ValueError("Unverified model or loaded release")
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    if props!=donor["properties"] or tool.tolist()!=release["tool_m"]:
        raise ValueError("Different arm or start")
    hist,train=cube.pan.banks(arm,carton,slides["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=add(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]+
             [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    train+=static["additions"]
    if io.digest(hist)!=static["registration"]["history_sha256"] or io.digest(train)!=static["registration"]["training_sha256"]:
        raise ValueError("Changed training or history bank")
    hist=add(hist,[dict(goal_m=static["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],release["tool_m"])])
    reg=dict(geometry=geometry(),sources=dict(refs),history_sha256=io.digest(hist),training_sha256=io.digest(train),
             model_sha256=static["model"]["sha256"],release_sha256=io.digest(state),design=donor["identity"],
             payload_kg=.150,rates_hz=[32,256],ticks=64,historical_min_m=.020,training_min_m=.004,
             caps=donor["caps"],limits=prep["limits"],selected_method="cube radial",maximum_runs=1)
    seal=io.digest(reg)
    goal=reg["geometry"]["goal_m"]
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["historical_min_m"]
    out=dict(schema="daedalus.frame_drain_collar.v1",registration=reg,registration_sha256=seal,
             gate=gate,tool_m=tool.tolist(),status="excluded",actions=None,ik=None,start_static=None,
             target_static=None,run=None,checks=None,qualified_end=None,
             scope="One authored geometric fixture, existing independently simulated loaded commissioning. "
                   "No fitting, fixture contact, inspection sensor, continuous clearance or hardware assessment.")
    if not gate["admitted"]:
        return out
    frame=frame_doc["evaluation_frame"]
    rot,off=cube.adapter.frame(frame)
    actions=cube.adapter.predict(static["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)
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
    for name,q,point in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
        out[name]=dowel.endpoint(arm,props,stock,q,point,donor["identity"]["mass_kg"],dict(donor,payload_kg=.150))
    if not all(out[k]["eligible"] for k in ("start_static","target_static")):
        out["status"]="withheld_static"
        return out
    run=loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,64,reg["design"]["inertia_kg_m2"],prep,mass=.150)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items())
            or (run["checks"]["completed"] and (trace[-1]["tick"]!=64 or not np.allclose(trace[-1]["reference_q_rad"],target,rtol=0,atol=1e-14)))):
        raise ValueError("Changed start, reference or trace")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=out["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(checks)!=set(release["checks"]):
        raise ValueError("Changed gates")
    passed=all(checks.values())
    out.update(run=run,checks=checks,status="passed" if passed else "failed",qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
