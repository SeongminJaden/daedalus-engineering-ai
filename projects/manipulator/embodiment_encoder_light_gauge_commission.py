"""Reduce the 40 × 90 mm encoder section wall by one fixed 0.5 mm gauge step."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_encoder_index_target as enc
from . import embodiment_encoder_deep_retime as controls

SECTION = (40,90,3.0)
MASS = .100


def report():
    io,cam=enc.io,enc.cam
    ctrl=io.pinned(controls.CONTROL)
    old,_,_=controls.inputs(ctrl)
    target=io.pinned(controls.prior.attr.SOURCE)
    p=target["plan"]
    if io.digest(p)!=target["plan_sha256"] or old["sources"].get(controls.prior.attr.SOURCE[0])!=controls.prior.attr.SOURCE[1]:
        raise ValueError("Different encoder registration")
    docs={name:io.pinned((name,sha)) for name,sha in p["sources"].items()}
    cam_doc=io.pinned(enc.CAM)
    src,dowel=cam.seq.prior.replay.source,cam.seq.prior.static.dowel
    donor,prep=docs[src.NOMINAL[0]],docs[src.parent.PREP[0]]
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    parent=geo.section_arm(original,tuple(old["section_mm"]))
    parent_props=geo.properties(parent)
    arm=geo.section_arm(parent,SECTION)
    props=geo.properties(arm)
    if (parent_props["design_sha256"]!=old["design"]["arm_sha256"] or old["section_mm"]!=[40,90,3.5]
            or old["payload_kg"]!=MASS or old["goal_m"]!=enc.goal() or old["caps"]!=p["caps"]
            or old["limits"]!=prep["limits"] or old["policy_sha256"]!=p["policies"]["radial"]):
        raise ValueError("Different design or control protocol")
    candidate=dict(mass_kg=old["design"]["mass_kg"]+(props["beam"]["mass_kg"]-parent_props["beam"]["mass_kg"]),
                   parent_sha256=parent_props["design_sha256"])
    case = prep["cases"]["short"]
    state = dict(q_rad=case["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=case["start_q_rad"])
    caps = p["caps"]
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant = enc.route.drain.loaded.timed.prior.mass_plant
    plan=dict(sources=dict((controls.CONTROL,controls.prior.attr.SOURCE,enc.CAM,src.NOMINAL,src.parent.PREP)),design=dict(donor["identity"],arm_sha256=props["design_sha256"],mass_kg=candidate["mass_kg"]),
              parent_arm_sha256=candidate["parent_sha256"],section_mm=list(SECTION),
              policy_sha256=old["policy_sha256"],goal_m=enc.goal(),payload_kg=MASS,reset=state,clock_ticks=[64,16,64],
              caps=caps,limits=prep["limits"],rates_hz=[32,256],training_sha256=p["training_sha256"],history_sha256=p["history_sha256"])
    out=dict(schema="daedalus.encoder_light_gauge_commission.v1",plan=plan,plan_sha256=io.digest(plan),
             baseline=controls.summarize(ctrl["run"],ctrl["checks"]),properties=props,parent_properties=parent_props,
             commissioning=dict(movement=None,hold=None),release=None,status="blocked_commissioning",admission=None,
             command_m=None,start_static=None,target_static=None,ik=None,run=None,checks=None,
             scope="Reused synthetic encoder target, known 100 g TCP payload throughout on the revised plant. Single inward 0.5 mm wall reduction with same outer stock. Independent folded reset; availability, installation and hardware unverified.")
    if state!=old["reset"] or props["design_sha256"]==parent_props["design_sha256"]:
        raise ValueError("Different reset or unchanged candidate plant")
    def movement(state,q,goal,ticks):
        run=plant.movement(arm,arm,stock,state,q,goal,ticks,donor["identity"]["inertia_kg_m2"],prep,mass=MASS)
        enc.comparison.verify_trace(run,state)
        return run
    for name,ticks in (("movement",64),("hold",16)):
        run=movement(state,case["target_q_rad"],case["target_tcp_m"],ticks)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=donor["commissioning"][name]["source_reference_sha256"]:
            raise ValueError("Changed commissioning references")
        gates=src.parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=src.parent.phase_handoff(run,gates,caps,candidate["mass_kg"])
        failures=[k for k in gates if not run["checks"][k]]
        failures += [k for k,v in (("requested_torque_nm",run["peak_requested_nm"]),("stress_pa",run["stress_pa"]),
                                   ("mass_kg",candidate["mass_kg"])) if v>caps[k]]
        if bool(failures)!=(state is None):
            raise ValueError("Inconsistent phase outcome")
        out["commissioning"][name]=dict(run=run,failures=failures,released=state is not None)
        if state is None:
            return out
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    hist,train=enc.banks(original,cam_doc,docs)
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Changed encoder admission bank")
    gate=enc.cube.pan.fixture.prior.s.admission(enc.goal(),tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=p["minimum_history_m"]
    out.update(release=state,tool_m=tool.tolist(),admission=gate,status="excluded")
    if not gate["admitted"]:
        return out
    frame=docs[enc.cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"]
    rot,off=enc.cube.adapter.frame(frame)
    base=docs[cam.learned.CUBE[0]]["model"]
    cmd=enc.cube.adapter.predict(base,1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(enc.goal())-off)),frame)["radial"]
    out.update(command_m=cmd,status="abstained")
    if cmd is None:
        return out
    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
    out.update(ik=ik,status="ik_failed")
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return out
    for key,q,g in (("start_static",state["q_rad"],tool),("target_static",ik["retarget_q_rad"],enc.goal())):
        out[key]=dowel.endpoint(arm,props,stock,q,g,candidate["mass_kg"],dict(donor,payload_kg=MASS))
    out["status"]="withheld_static"
    if not all(out[k]["eligible"] for k in ("start_static","target_static")):
        return out
    run=movement(state,ik["retarget_q_rad"],enc.goal(),64)
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
    checks.update(mass=out["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    if set(checks)!=set(docs[enc.route.drain.RELEASE[0]]["checks"]):
        raise ValueError("Changed task gate roster")
    out.update(run=run,checks=checks,status="passed" if all(checks.values()) else "failed")
    return out


def validate_handoffs(out):
    plan=out["plan"]
    if enc.io.digest(plan)!=out["plan_sha256"] or plan["payload_kg"]!=MASS or plan["clock_ticks"]!=[64,16,64] or tuple(plan["section_mm"])!=SECTION:
        raise ValueError("Invalid selected design protocol")
    if plan["parent_arm_sha256"]==plan["design"]["arm_sha256"]:
        raise ValueError("Missing revised design identity")
    state=plan["reset"]
    for name in ("movement","hold"):
        phase=out["commissioning"][name]
        if state is None:
            if phase is not None:
                raise ValueError("Commissioning continued after failure")
            continue
        run=phase["run"]
        enc.comparison.verify_trace(run,state)
        gates = enc.cam.seq.prior.replay.source.parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        actual=enc.cam.seq.prior.replay.source.parent.phase_handoff(run,gates,plan["caps"],plan["design"]["mass_kg"])
        if (actual is not None)!=phase["released"] or bool(phase["failures"])!=(actual is None):
            raise ValueError("Changed phase authorization")
        state=actual
    if out["release"]!=state:
        raise ValueError("Different commissioning release")
    if out["run"] is not None:
        if state is None or not all(out[k]["eligible"] for k in ("start_static","target_static")):
            raise ValueError("Movement without eligible start")
        enc.comparison.verify_trace(out["run"],state)
        if out["status"]!=("passed" if all(out["checks"].values()) else "failed"):
            raise ValueError("Motion verdict contradicts the recorded checks")


if __name__=="__main__":
    record=report()
    validate_handoffs(record)
    print(json.dumps(record,sort_keys=True,indent=2,allow_nan=False))
