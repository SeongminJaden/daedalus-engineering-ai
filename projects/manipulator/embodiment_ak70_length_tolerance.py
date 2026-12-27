"""Two discrete manufactured-length samples, independently commissioned at 120 g."""
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_short_link_120g as baseline

loaded, io = baseline.loaded, baseline.io
NOMINAL = ("embodiment-ak70-short-link-120g-v1.json",
           "4bba30df3adb29e95d0ef83b680d1647edbf35cfcf8ab63ef6ec26282e55e877")
OFFSETS_M = (-.001,.001)


def variant(geo,bc,center,offset,drive_mass):
    if offset not in OFFSETS_M:
        raise ValueError("Unregistered length sample")
    arm = bc._changed_forearm_length(center,offset)
    props = geo.properties(arm)
    previous = geo.properties(center)
    if (not math.isclose(props["beam"]["length_m"]-previous["beam"]["length_m"],offset,abs_tol=1e-14)
            or not math.isclose(arm.joint("j4_wrist_roll").origin_transform()[0,3]
                                -center.joint("j4_wrist_roll").origin_transform()[0,3],offset)
            or props["beam"]["section"]!=previous["beam"]["section"] or props["com_inertia_kg_m2"]==previous["com_inertia_kg_m2"]):
        raise ValueError("Invalid length or changed section")
    return arm,props,props["beam"]["mass_kg"]+drive_mass


def evaluate(offset,center,nom,p,donor,prep,specs,model,frame):
    enc,cube = loaded.enc,loaded.cube
    dowel = enc.cam.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm,props,mass=variant(geo,bc,center,offset,nom["catalog_parts"]["candidate"]["mass_kg"])
    measure=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=enc.route.drain.loaded.timed.prior.mass_plant
    payload=p["payload_kg"]
    out=dict(offset_m=offset,properties=props,mass_kg=mass,parent_design_sha256=p["design"]["arm_sha256"],
             commissioning={},release=None,tasks={k:dict(status="blocked_commissioning",run=None,checks=None) for k in specs})
    def solve(goal,seed):
        return bc.solve_position(arm,goal,seed,.0001,[4.]*6,70,2700.)
    def endpoint(q,goal):
        return dowel.endpoint(arm,props,measure,q,goal,mass,dict(donor,payload_kg=payload))
    def movement(start,target,goal,ticks):
        r=plant.movement(arm,arm,measure,start,target,goal,ticks,p["design"]["inertia_kg_m2"],prep,mass=payload)
        enc.comparison.verify_trace(r,start)
        if r["checks"]["completed"] and (r["trace"][-1]["tick"]!=ticks or not np.allclose(
                r["trace"][-1]["reference_q_rad"],target,atol=1e-14,rtol=0)):
            raise ValueError("Changed endpoint or clock")
        return r

    ik=solve(p["commission_goal_m"],p["commission_ik_seed_rad"])
    out["commission_ik"]=ik
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return out
    target=ik["retarget_q_rad"]
    out["commission_static"]=endpoint(target,p["commission_goal_m"])
    if not out["commission_static"]["eligible"]:
        return out
    state=p["reset"]
    caps=p["caps"]
    parent=enc.cam.seq.prior.replay.source.parent
    for phase,ticks in (("movement",64),("hold",16)):
        r=movement(state,target,p["commission_goal_m"],ticks)
        gates=parent.commissioning.MOTION_GATES
        if phase=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=parent.phase_handoff(r,gates,caps,mass)
        fails=[k for k in gates if not r["checks"][k]]
        fails.extend(k for k,v in (("requested_torque_nm",r["peak_requested_nm"]),("stress_pa",r["stress_pa"]),
                                   ("mass_kg",mass)) if v>caps[k])
        if bool(fails)!=(state is None):
            raise ValueError("Inconsistent commissioning gate")
        out["commissioning"][phase]=dict(run=r,failures=fails)
        if state is None:
            return out
    out["release"]=state
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    rot,off=cube.adapter.frame(frame)
    seeds=dict([("carried",state["q_rad"]),*baseline.short.control.roster.seeds(state["q_rad"])])
    for name,(goal,hist,train) in specs.items():
        row=out["tasks"][name]
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
        row.update(status="excluded",admission=gate,release_sha256=io.digest(state),tool_m=tool.tolist())
        if not gate["admitted"]:
            continue
        cmd=cube.adapter.predict(model,1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)["radial"]
        row.update(status="abstained",command_m=cmd)
        if cmd is None:
            continue
        seed=seeds[p["task_seeds"][name]]
        row.update(status="seed_outside_travel",seed_rad=seed)
        if not arm.within_limits(seed,tol=0):
            continue
        ik=solve(cmd,seed)
        row.update(status="ik_failed",ik=ik)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        q=ik["retarget_q_rad"]
        row.update(start_static=endpoint(state["q_rad"],tool),target_static=endpoint(q,goal),status="withheld_static")
        if not all(row[k]["eligible"] for k in ("start_static","target_static")):
            continue
        r=movement(state,q,goal,64)
        checks={k:v for k,v in r["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        checks.update(mass=mass<=caps["mass_kg"],torque_budget=r["peak_requested_nm"]<=caps["requested_torque_nm"],
                      stress_budget=r["stress_pa"]<=caps["stress_pa"])
        if set(checks)!=loaded.choice.panel.GATES:
            raise ValueError("Changed task gates")
        row.update(status="passed" if all(checks.values()) else "failed",checks=checks,run=r)
    return out


def report(checkpoint=None):
    old,nom,drain=map(io.pinned,(NOMINAL,loaded.source.AK70,loaded.choice.panel.PINS["drain"]))
    p=old["plan"]
    enc=loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    prep,donor=map(io.pinned,(src.parent.PREP,src.NOMINAL))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    center,props,mass=baseline.short.intervention.design_pair(geo,bc,nom)
    if (io.digest(p)!=old["plan_sha256"] or props["design_sha256"]!=p["design"]["arm_sha256"]
            or p["design"]["mass_kg"]!=mass or p["payload_kg"]!=.120 or p["limits"]!=prep["limits"]
            or donor["caps"]!=p["caps"] or p["ticks"]!=[64,16,64] or p["rates_hz"]!=[32,256]):
        raise ValueError("Unmatched nominal design or protocol")
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    specs,model,frame=loaded.registrations(original,nom,drain)
    if (model["sha256"]!=p["policy_sha256"] or any(g!=p["goals_m"][k] or io.digest(h)!=p["history_sha256"][k]
            or io.digest(t)!=p["training_sha256"][k] for k,(g,h,t) in specs.items())):
        raise ValueError("Different policy or geometry registration")
    plan=dict(nominal_source=dict([NOMINAL]),nominal_plan_sha256=old["plan_sha256"],offsets_m=OFFSETS_M,
              selection=None,scope="Each variant retargets the fixed commissioning world datum and runs encoder "
              "and drain independently from its own release with the archived seed rules. No retries.")
    out=dict(schema="daedalus.ak70_length_tolerance.v1",plan=plan,plan_sha256=io.digest(plan),
             nominal_properties=props, nominal_mass_kg=mass, nominal_tasks={k:baseline.summary(r) for k,r in old["tasks"].items()},
             samples=[],scope="Discrete synthetic samples, no continuous manufacturing tolerance or hardware guarantee.")
    for offset in OFFSETS_M:
        out["samples"].append(evaluate(offset,center,nom,p,donor,prep,specs,model,frame))
        if checkpoint is not None:
            checkpoint.write_text(json.dumps(out,sort_keys=True,allow_nan=False))
    return out


if __name__=="__main__":
    print(json.dumps(report(Path("/tmp/daedalus-ak70-length-tolerance.partial.json")),sort_keys=True,indent=2,allow_nan=False))
