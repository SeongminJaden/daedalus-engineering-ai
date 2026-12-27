"""World-datum commissioning and two independent point tasks for the 125.462 mm forearm."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_encoder_shorter_link as intervention

control = intervention.control
loaded, io = control.loaded, control.io
STATIC = ("embodiment-ak70-encoder-shorter-link-v1.json",
          "5590f4abe6fc1e3b033be8587eabebee620a8c5662ae36a1fcb7868f4314972f")


def report():
    short, prior, nominal, ref_drain = map(io.pinned,(STATIC,control.SOURCE,loaded.source.AK70,loaded.choice.panel.PINS["drain"]))
    control.handoff(prior)
    enc, cube = loaded.enc, loaded.cube
    p = prior["plan"]
    src, dowel = enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    prep, donor = map(io.pinned,(src.parent.PREP,src.NOMINAL))
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm,props,mass = intervention.design_pair(geo,bc,nominal)
    selected = short["candidate"]["selected"]
    if (io.digest(short["plan"])!=short["plan_sha256"] or short["plan"]["source"].get(control.SOURCE[0])!=control.SOURCE[1]
            or selected!="wrist_pitch_plus" or props!=short["candidate"]["properties"] or mass!=short["candidate"]["mass_kg"]
            or p["limits"]!=prep["limits"] or p["caps"]!=donor["caps"] or p["payload_kg"]!=loaded.MASS):
        raise ValueError("Changed section or physical protocol")
    original = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    specs,model,frame = loaded.registrations(original,nominal,ref_drain)
    if any(io.digest(hist)!=p["history_sha256"][k] or io.digest(train)!=p["training_sha256"][k] or goal!=p["goals_m"][k]
           for k,(goal,hist,train) in specs.items()):
        raise ValueError("Changed task registrations")
    case = prep["cases"]["short"]
    plan = dict(sources=dict((STATIC,control.SOURCE,loaded.source.AK70,loaded.choice.panel.PINS["drain"],src.parent.PREP,src.NOMINAL)),
                design=dict(p["design"],arm_sha256=props["design_sha256"],mass_kg=mass),parent=p["design"],
                reset=p["reset"], commission_goal_m=case["target_tcp_m"],commission_ik_seed_rad=case["target_q_rad"],
                goals_m=p["goals_m"], ticks=p["ticks"],rates_hz=p["rates_hz"],payload_kg=loaded.MASS,
                caps=p["caps"],limits=p["limits"],policy_sha256=p["policy_sha256"],
                task_seeds=dict(encoder=selected,drain="carried"),history_sha256=p["history_sha256"],training_sha256=p["training_sha256"])
    out = dict(schema="daedalus.ak70_short_link_commission.v1",plan=plan,plan_sha256=io.digest(plan),commissioning={},
               release=None,tasks={k:dict(status="blocked_commissioning",run=None,checks=None) for k in specs},
               scope="Independent folded reset; changed commissioning joint target preserves registered world datum. "
                     "Both point tasks restart at the same shorter-arm release. No physical inspection or contact.")
    def solve(goal,seed):
        return bc.solve_position(arm,goal,seed,.0001,[4.]*6,70,2700.)
    def reached(ik):
        return ik["position_status"]=="reached" and ik["within_joint_limits"]
    state = p["reset"]
    commission_ik = solve(case["target_tcp_m"],case["target_q_rad"])
    out["commission_ik"] = commission_ik
    if not reached(commission_ik):
        return out
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant = enc.route.drain.loaded.timed.prior.mass_plant
    def movement(start,target,goal,ticks):
        run = plant.movement(arm,arm,stock,start,target,goal,ticks,p["design"]["inertia_kg_m2"],prep,mass=loaded.MASS)
        enc.comparison.verify_trace(run,start)
        if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=ticks or not np.allclose(
                run["trace"][-1]["reference_q_rad"],target,atol=1e-14,rtol=0)):
            raise ValueError("Changed joint target or clock")
        return run
    cap = p["caps"]
    for phase,ticks in (("movement",64),("hold",16)):
        run=movement(state,commission_ik["retarget_q_rad"],case["target_tcp_m"],ticks)
        gates=src.parent.commissioning.MOTION_GATES
        if phase=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=src.parent.phase_handoff(run,gates,cap,mass)
        failures=[k for k in gates if not run["checks"][k]]
        failures.extend(k for k,v in (("requested_torque_nm",run["peak_requested_nm"]),("stress_pa",run["stress_pa"]),
                                      ("mass_kg",mass)) if v>cap[k])
        if bool(failures)!=(state is None):
            raise ValueError("Inconsistent release")
        out["commissioning"][phase]=dict(run=run,failures=failures)
        if state is None:
            return out
    out["release"]=state
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    rot,off=cube.adapter.frame(frame)
    seeds=dict([("carried",state["q_rad"]),*control.roster.seeds(state["q_rad"])])
    for k,(goal,hist,train) in specs.items():
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
        row=out["tasks"][k]
        row.update(status="excluded",admission=gate,tool_m=tool.tolist(),release_sha256=io.digest(state))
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
        ik=solve(cmd,seed)
        row.update(ik=ik,status="ik_failed")
        if not reached(ik):
            continue
        target=ik["retarget_q_rad"]
        for phase,q,xyz in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
            row[phase]=dowel.endpoint(arm,props,stock,q,xyz,mass,dict(donor,payload_kg=loaded.MASS))
        row["status"]="withheld_static"
        if not all(row[n]["eligible"] for n in ("start_static","target_static")):
            continue
        run=movement(state,target,goal,64)
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        checks.update(mass=mass<=cap["mass_kg"],torque_budget=run["peak_requested_nm"]<=cap["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=cap["stress_pa"])
        if set(checks)!=loaded.choice.panel.GATES:
            raise ValueError("Changed task gates")
        row.update(run=run,checks=checks,status="passed" if all(checks.values()) else "failed")
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
