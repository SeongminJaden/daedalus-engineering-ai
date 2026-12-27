"""Registered 120 g commissioning and two point tasks, anchored to the 110 g experiment."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_label_arbor_lengths as arbor

short, loaded, io = arbor.short, arbor.loaded, arbor.io
PAYLOAD_KG = .120


def commission(arm, movement, plan, baseline):
    parent = loaded.enc.cam.seq.prior.replay.source.parent
    target = baseline["commission_ik"]["retarget_q_rad"]
    if np.linalg.norm(forward_kinematics(arm,target).tool_position()-plan["commission_goal_m"])>.0001:
        raise ValueError("Changed commissioning world datum")
    phases, state = {}, plan["reset"]
    for phase,ticks in (("movement",64),("hold",16)):
        run = movement(state,target,plan["commission_goal_m"],ticks)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=baseline["commissioning"][phase]["run"]["source_reference_sha256"]:
            raise ValueError("Changed commissioning references")
        gates = parent.commissioning.MOTION_GATES
        if phase == "hold":
            gates = (*gates,"terminal_joint","terminal_speed","tracking")
        state = parent.phase_handoff(run,gates,plan["caps"],plan["design"]["mass_kg"])
        failures = [name for name in gates if not run["checks"][name]]
        failures.extend(k for k,v in (("requested_torque_nm",run["peak_requested_nm"]),("stress_pa",run["stress_pa"]),
                                      ("mass_kg",plan["design"]["mass_kg"])) if v>plan["caps"][k])
        if bool(failures)!=(state is None):
            raise ValueError("Contradictory phase authorization")
        phases[phase] = dict(run=run,failures=failures)
        if state is None:
            break
    return phases,state


def summary(row):
    run = row["run"]
    if run is None:
        return dict(status=row["status"],metrics=None,trace_sha256=None)
    return dict(status=row["status"],trace_sha256=run["trace_sha256"],metrics=dict(
        torque_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],error_m=run["trace"][-1]["error_m"],
        gap_mm=run["min_gap_mm"]))


def report():
    baseline,nominal,drain_control = map(io.pinned,(arbor.SHORT,loaded.source.AK70,loaded.choice.panel.PINS["drain"]))
    old_release = arbor.release(baseline)
    old = baseline["plan"]
    enc,cube=loaded.enc,loaded.cube
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    prep,donor=map(io.pinned,(src.parent.PREP,src.NOMINAL))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm,props,mass=short.intervention.design_pair(geo,bc,nominal)
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    specs,model,frame=loaded.registrations(original,nominal,drain_control)
    if (old["design"]["arm_sha256"]!=props["design_sha256"] or old["design"]["mass_kg"]!=mass
            or old["policy_sha256"]!=model["sha256"] or old["limits"]!=prep["limits"] or old["caps"]!=donor["caps"]
            or any(old["goals_m"][k]!=g or old["training_sha256"][k]!=io.digest(t) or old["history_sha256"][k]!=io.digest(h)
                   for k,(g,h,t) in specs.items())):
        raise ValueError("Changed model, assembly, goals or registration")
    sources=dict(old["sources"]);sources[arbor.SHORT[0]]=arbor.SHORT[1]
    plan=dict(old,payload_kg=PAYLOAD_KG,baseline_plan_sha256=baseline["plan_sha256"],sources=sources)
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    def movement(state,target,goal,ticks):
        run=enc.route.drain.loaded.timed.prior.mass_plant.movement(
            arm,arm,stock,state,target,goal,ticks,plan["design"]["inertia_kg_m2"],prep,mass=plan["payload_kg"])
        enc.comparison.verify_trace(run,state)
        if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=ticks or not np.allclose(
                run["trace"][-1]["reference_q_rad"],target,atol=1e-14,rtol=0)):
            raise ValueError("Changed movement endpoint or clock")
        return run
    out=dict(schema="daedalus.ak70_short_link_120g.v1",plan=plan,plan_sha256=io.digest(plan),
             baseline_release_sha256=io.digest(old_release),baseline_tasks={k:summary(r) for k,r in baseline["tasks"].items()},
             tasks={k:dict(status="blocked_commissioning",run=None,checks=None) for k in specs},
             scope="One known 120 g payload throughout plant, controller and beam. Reused synthetic tasks, "
                   "independent approaches from one release, no interpolation or installed hardware assessment.")
    phases,state=commission(arm,movement,plan,baseline)
    out.update(commissioning=phases,release=state)
    if state is None:
        return out
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    rot,off=cube.adapter.frame(frame)
    seeds=dict([("carried",state["q_rad"]),*short.control.roster.seeds(state["q_rad"])])
    for k,(goal,hist,train) in specs.items():
        row=out["tasks"][k]
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
        row.update(status="excluded",admission=gate,release_sha256=io.digest(state),tool_m=tool.tolist())
        if not gate["admitted"]:
            continue
        cmd=cube.adapter.predict(model,1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)["radial"]
        row.update(status="abstained",command_m=cmd)
        if cmd is None:
            continue
        seed=seeds[plan["task_seeds"][k]]
        row.update(status="seed_outside_travel",seed_rad=seed)
        if not arm.within_limits(seed,tol=0):
            continue
        ik=bc.solve_position(arm,cmd,seed,.0001,[4.]*6,70,2700.)
        row.update(status="ik_failed",ik=ik)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        target=ik["retarget_q_rad"]
        for phase,q,xyz in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
            row[phase]=dowel.endpoint(arm,props,stock,q,xyz,mass,dict(donor,payload_kg=plan["payload_kg"]))
        row["status"]="withheld_static"
        if not all(row[n]["eligible"] for n in ("start_static","target_static")):
            continue
        run=movement(state,target,goal,64)
        checks={n:v for n,v in run["checks"].items() if n not in ("terminal_joint","terminal_speed")}
        checks.update(mass=mass<=plan["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=plan["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=plan["caps"]["stress_pa"])
        if set(checks)!=loaded.choice.panel.GATES:
            raise ValueError("Changed task gates")
        row.update(run=run,checks=checks,status="passed" if all(checks.values()) else "failed")
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
