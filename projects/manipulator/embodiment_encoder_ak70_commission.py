"""Known 100 g encoder task with one catalog AK70 shoulder rotor on the fixed tall-section arm."""
import json
import hashlib
import math
from dataclasses import asdict
from pathlib import Path
from drivetrain import sourced

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_encoder_index_target as enc
from . import embodiment_encoder_deep_retime as controls

from . import embodiment_demo_pose_drive as catalog

SECTION = (40,90,3.5)
DRIVE = "cubemars_ak70_10_kv100"
MASS = .100


def part(pid):
    if hashlib.sha256(Path(sourced.__file__).read_bytes()).hexdigest()!=catalog.CATALOG_SHA:
        raise ValueError("Changed drive catalog")
    m=sourced.sourced_motor(pid)
    m.check_provenance()
    if m.nominal_voltage_v!=48 or min(m.mass_kg,m.rotor_inertia_kg_m2,m.gear_ratio,m.nominal_torque_nm,m.nominal_speed_rad_s)<=0:
        raise ValueError("Incompatible integrated drive")
    return dict(id=pid,part_number=m.part_number,mass_kg=m.mass_kg,rotor_kg_m2=m.rotor_inertia_kg_m2,
                ratio=m.gear_ratio,inertia_kg_m2=m.rotor_inertia_kg_m2*m.gear_ratio**2,nominal_voltage_v=m.nominal_voltage_v,
                rated_torque_nm=m.nominal_torque_nm,rated_speed_rad_s=m.nominal_speed_rad_s,
                documents=[asdict(d) for d in m.documents],value_sources=[asdict(v) for v in m.value_sources])


def execute():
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
    old_part,new_part=part(old["design"]["drive"]),part(DRIVE)
    if (not math.isclose(old_part["mass_kg"]+props["beam"]["mass_kg"],old["design"]["mass_kg"],abs_tol=1e-12)
            or old_part["inertia_kg_m2"]!=old["design"]["inertia_kg_m2"] or props!=parent_props):
        raise ValueError("Invalid baseline drive and mass convention")
    candidate=dict(mass_kg=new_part["mass_kg"]+props["beam"]["mass_kg"],parent_sha256=parent_props["design_sha256"])
    if [j.name for j in arm.actuated_joints()].index("j2_shoulder")!=1:
        raise ValueError("Changed shoulder index")
    case = prep["cases"]["short"]
    state = dict(q_rad=case["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=case["start_q_rad"])
    caps = p["caps"]
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant = enc.route.drain.loaded.timed.prior.mass_plant
    plan=dict(sources=dict((controls.CONTROL,controls.prior.attr.SOURCE,enc.CAM,src.NOMINAL,src.parent.PREP)),design=dict(arm_sha256=props["design_sha256"],mass_kg=candidate["mass_kg"],drive=DRIVE,inertia_kg_m2=new_part["inertia_kg_m2"]),
              parent_design=old["design"],catalog_sha256=catalog.CATALOG_SHA,section_mm=list(SECTION),
              policy_sha256=old["policy_sha256"],goal_m=enc.goal(),payload_kg=MASS,reset=state,clock_ticks=[64,16,64],
              caps=caps,limits=prep["limits"],rates_hz=[32,256],training_sha256=p["training_sha256"],history_sha256=p["history_sha256"])
    out=dict(schema="daedalus.encoder_ak70_commission.v1",plan=plan,plan_sha256=io.digest(plan),
             baseline=controls.summarize(ctrl["run"],ctrl["checks"]),catalog_parts=dict(parent=old_part,candidate=new_part),properties=props,
             commissioning=dict(movement=None,hold=None),release=None,status="blocked_commissioning",admission=None,
             command_m=None,start_static=None,target_static=None,ik=None,run=None,checks=None,
             scope="Reused synthetic encoder target, known 100 g TCP payload throughout on the revised plant. Ideal output rotor in shoulder dynamics and matching feedforward. Mass cap covers forearm plus shoulder drive; proximal housing attachment, mount inertia, drive losses, torque-speed envelope and thermal duty unassessed.")
    if state!=old["reset"] or DRIVE==old["design"]["drive"]:
        raise ValueError("Different reset or unchanged candidate plant")
    def movement(state,q,goal,ticks):
        run=plant.movement(arm,arm,stock,state,q,goal,ticks,new_part["inertia_kg_m2"],prep,mass=MASS)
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
    parent,design=plan["parent_design"],plan["design"]
    if (parent["arm_sha256"]!=design["arm_sha256"] or parent["drive"]==design["drive"] or design["drive"]!=DRIVE
            or design["inertia_kg_m2"]!=part(DRIVE)["inertia_kg_m2"] or parent["inertia_kg_m2"]==design["inertia_kg_m2"]):
        raise ValueError("Different arm or missing rotor replacement")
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


def report():
    record=execute()
    validate_handoffs(record)
    phases=[p["run"] for p in record["commissioning"].values() if p]
    if record["run"] is not None:
        phases.append(record["run"])
    runs=[r for phase in phases for r in phase["trace"]]
    # Joint index 1 is the registered j2_shoulder axis in this unchanged six-axis assembly.
    peak=max(abs(r["command"]["requested_nm"][1]) for r in runs if r["command"])
    speed=max(abs(r["qd_rad_s"][1]) for r in runs)
    m=record["catalog_parts"]["candidate"]
    record["shoulder_screen"]=dict(peak_demand_nm=peak,peak_speed_rad_s=speed,
        torque_below_rating=peak<=m["rated_torque_nm"],speed_below_rating=speed<=m["rated_speed_rad_s"],
        installed_qualification=None)
    return record


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
