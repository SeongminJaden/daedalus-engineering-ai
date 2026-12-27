"""Replay label-roll only after verifying the same arm's independent 150 g commissioning."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission as commissioning
from . import embodiment_frame_label_roll_loaded_retime as timed
from . import embodiment_frame_diagonal_cube_transfer as cube

io,seq=timed.io,timed.seq
CONTROL=("embodiment-frame-label-roll-loaded-retime-v1.json","9beea0a23e186fac47562d73e6680310397ca61ee8f2cce7c2661eb9ad1591cb")
HEAVY=("embodiment-indicator-loaded-comparator-v1.json","3cda8ac013308ff5e7729f9a1a64ea908dbd67953ee25e11bc618ac180961cf5")


def verified_release(heavy,donor,prep):
    p=heavy["task_protocol"]
    if (heavy["identity"]!=donor["identity"] or heavy["section_mm"]!=donor["section_mm"]
            or p["payload_kg"]!=.150 or commissioning.payload.MASS!=.150 or p["caps"]!=donor["caps"]
            or p["limits"]!=prep["limits"] or prep["limits"]!=donor["limits"]):
        raise ValueError("Unmatched heavy commissioning")
    case=prep["cases"]["short"]
    state=dict(q_rad=case["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=case["start_q_rad"])
    phases={}
    for name,ticks in (("movement",64),("hold",16)):
        phase=heavy["phases"][name]
        if state is None:
            if phase is not None:
                raise ValueError("Phase after failed release")
            phases[name]=None
            continue
        r=phase["run"]
        trace=r["trace"]
        if (io.digest(trace)!=r["trace_sha256"] or r["ticks"]!=ticks or
                any(trace[0][k]!=v for k,v in state.items()) or r["source_reference_sha256"]!=
                donor["commissioning"][name]["source_reference_sha256"] or
                io.digest([dict(time_s=row["time_s"],reference_q_rad=row["reference_q_rad"]) for row in trace])!=r["source_reference_sha256"]):
            raise ValueError("Different commissioning trace or reference")
        gates=seq.prior.replay.source.parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=seq.prior.replay.source.parent.phase_handoff(r,gates,p["caps"],heavy["identity"]["mass_kg"])
        if phase["released"]!=(state is not None) or bool(phase["failures"])!=(state is None):
            raise ValueError("Different phase verdict")
        phases[name]=dict(ticks=ticks,trace=r["trace_sha256"],released=phase["released"],failures=phase["failures"],
                          peak_requested_nm=r["peak_requested_nm"],stress_pa=r["stress_pa"])
    if state!=heavy["release"]:
        raise ValueError("Different loaded release")
    return phases,state


def report():
    src=seq.prior.replay.source
    refs=(CONTROL,HEAVY,timed.prior.prior.replay.SOURCE,cube.d.selector.PAN,cube.pan.prior.ADAPTED,
          cube.pan.prior.curriculum.audit.CARTON,cube.pan.prior.curriculum.audit.MODEL,cube.prior.DIRECT,src.NOMINAL,src.parent.PREP)
    control,heavy,static,old,slides,carton,framed,direct,donor,prep=map(io.pinned,refs)
    reg=control["registration"]
    if (reg["payload_kg"]!=.15 or reg["commissioned_payload_kg"]!=.125 or not control["candidate"]["passed"]
            or io.digest(reg)!=control["registration_sha256"] or io.digest(control["run"]["trace"])!=control["candidate"]["trace_sha256"]
            or reg["model"]!=static["model"]["sha256"] or reg["goal_m"]!=static["registration"]["goal_m"]
            or reg["design"]!=heavy["identity"] or heavy["sources"].get(src.NOMINAL[0])!=src.NOMINAL[1]
            or heavy["sources"].get(src.parent.PREP[0])!=src.parent.PREP[1]):
        raise ValueError("Unmatched conditional replay")
    phases,state=verified_release(heavy,donor,prep)
    plan=dict(sources=dict(refs),commissioning_origin="archived independently loaded folded-rest movement and hold",
              commissioning_ticks=[64,16],release_sha256=io.digest(state) if state else None,
              conditional_release_sha256=reg["start_sha256"],goal_m=reg["goal_m"],model=reg["model"],
              task_ticks=64,rates_hz=reg["rates_hz"],design=reg["design"],caps=reg["caps"],limits=reg["limits"],payload_kg=.15)
    res=dict(schema="daedalus.frame_label_roll_loaded_commission.v1",plan=plan,plan_sha256=io.digest(plan),
             commissioning=phases,release=state,conditional_control=control["candidate"],status="blocked_commissioning",
             command=None,ik=None,admission=None,start_static=None,target_static=None,checks=None,run=None,qualified_end=None)
    if state is None:
        return res
    arm_src=seq.prior.static.dowel
    geo,bc=arm_src.sim.source.transfer.wall,arm_src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"]:
        raise ValueError("Different plant")
    hist,train=cube.pan.banks(arm,carton,slides["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=add(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],old["tool_m"])]+
             [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    train+=static["additions"]
    if io.digest(hist)!=static["registration"]["history_sha256"] or io.digest(train)!=static["registration"]["training_sha256"]:
        raise ValueError("Changed registered history or lessons")
    goal=reg["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
    res.update(tool_m=tool.tolist(),conditional_start_tcp_change_m=math.dist(tool,direct["tool_m"]),admission=gate,status="excluded")
    if not gate["admitted"]:
        return res
    frame=framed["evaluation_frame"]
    rot,off=cube.adapter.frame(frame)
    actions=cube.adapter.predict(static["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)
    cmd=actions["radial"]
    res.update(actions=actions,command=cmd,status="abstained")
    if cmd is None:
        return res
    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
    res.update(ik=ik,status="ik_failed")
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return res
    target=ik["retarget_q_rad"]
    stock=arm_src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    for name,q,point in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
        res[name]=arm_src.endpoint(arm,props,stock,q,point,donor["identity"]["mass_kg"],dict(donor,payload_kg=.150))
    if not all(res[k]["eligible"] for k in ("start_static","target_static")):
        res["status"]="withheld_static"
        return res
    run=timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,64,reg["design"]["inertia_kg_m2"],prep,mass=.150)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items()) or
            (run["checks"]["completed"] and (trace[-1]["tick"]!=64 or not np.allclose(trace[-1]["reference_q_rad"],target,rtol=0,atol=1e-14)))):
        raise ValueError("Task lost release or retargeted reference")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=res["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(checks)!=set(control["candidate"]["checks"]):
        raise ValueError("Changed task checks")
    passed=all(checks.values())
    res.update(run=run,checks=checks,status="passed" if passed else "failed",qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return res


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
