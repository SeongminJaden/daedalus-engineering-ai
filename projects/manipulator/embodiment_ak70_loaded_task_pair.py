"""One 110 g commissioning and two independently initialized old point tasks."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_ak70_payload_envelope as envelope

terms = envelope.terms
choice = terms.choice
source = choice.sections.pair.drain
enc, cube = source.enc, source.enc.cube
io = enc.io
MASS = .110
FORECAST = ("embodiment-ak70-payload-envelope-v1.json",
            "31500065821969e10ed600cece93744b98d24238bfe1f260a8f4bb31d73546ca")


def registrations(original, nominal, drain_control):
    encoder, cam = map(io.pinned,(source.drive.controls.prior.attr.SOURCE,enc.CAM))
    reg = encoder["plan"]
    docs = {k:io.pinned((k,h)) for k,h in reg["sources"].items()}
    hist, train = enc.banks(original,cam,docs)
    if io.digest(hist)!=reg["history_sha256"] or io.digest(train)!=reg["training_sha256"]:
        raise ValueError("Changed encoder geometry bank")
    result = {"encoder":(reg["fixture"]["goal_m"], hist, train)}
    dreg = io.pinned(source.DRAIN)["registration"]
    docs = {k:io.pinned((k,h)) for k,h in dreg["sources"].items()}
    model = docs[enc.cam.learned.CUBE[0]]
    hist,train = cube.pan.banks(original,docs[cube.pan.prior.curriculum.audit.CARTON[0]],
                                docs[enc.cam.learned.SLIDES[0]]["training_rows"])
    direct,pan,label = [docs[r[0]] for r in (cube.prior.DIRECT,cube.d.selector.PAN,enc.route.drain.RELEASE)]
    mid = cube.midpoint(cube.adapter.fmt.ROOT)
    append = cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist = append(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]
                  +[dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    hist = append(hist,[dict(goal_m=model["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],label["tool_m"])])
    train += model["additions"]
    hist = append(hist,[dict(goal_m=nominal["plan"]["goal_m"],tool_m=nominal["tool_m"])])
    if io.digest(hist)!=drain_control["plan"]["history_sha256"] or io.digest(train)!=drain_control["plan"]["training_sha256"]:
        raise ValueError("Changed drain geometry bank")
    result["drain"] = (dreg["geometry"]["goal_m"],hist,train)
    if dreg["model_sha256"]!=reg["policies"]["radial"] or model["model"]["sha256"]!=dreg["model_sha256"]:
        raise ValueError("Different archived frozen policy")
    return result, model["model"], docs[cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"]


def report():
    nominal,drain_control,forecast = map(io.pinned,(source.AK70,choice.panel.PINS["drain"],FORECAST))
    source.release(nominal)
    p = nominal["plan"]
    if nominal["release"]!=drain_control["start"] or p["design"]!=forecast["design"] or str(MASS) not in forecast["peak_nm_by_load_kg"]:
        raise ValueError("Different fixed-motion control")
    src, dowel = enc.cam.seq.prior.replay.source, enc.cam.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    prep,donor = map(io.pinned,(src.parent.PREP,src.NOMINAL))
    original = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    arm = geo.section_arm(original,p["section_mm"])
    props = geo.properties(arm)
    if props!=nominal["properties"] or p["limits"]!=prep["limits"]:
        raise ValueError("Changed arm or gates")
    specs,model,frame = registrations(original,nominal,drain_control)
    plan = dict(sources=dict((source.AK70,choice.panel.PINS["drain"],FORECAST,src.parent.PREP,src.NOMINAL)),
                design=p["design"],policy_sha256=p["policy_sha256"],payload_kg=MASS,ticks=[64,16,64],
                goals_m={k:v[0] for k,v in specs.items()},history_sha256={k:io.digest(v[1]) for k,v in specs.items()},
                training_sha256={k:io.digest(v[2]) for k,v in specs.items()},rates_hz=p["rates_hz"],caps=p["caps"],limits=p["limits"],reset=p["reset"])
    out = dict(schema="daedalus.ak70_loaded_task_pair.v1",plan=plan,plan_sha256=io.digest(plan),commissioning={},
               release=None, tasks={k:dict(status="blocked_commissioning",run=None,checks=None) for k in specs},
               forecast_peak_nm=forecast["peak_nm_by_load_kg"][str(MASS)],
               scope="Single known payload on a synthetic commissioned plant. Each reused point task starts "
                     "from the same achieved 110 g release. No sequential route, contact or hardware evidence.")
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant = enc.route.drain.loaded.timed.prior.mass_plant
    def movement(state,target,goal,ticks):
        run=plant.movement(arm,arm,stock,state,target,goal,ticks,p["design"]["inertia_kg_m2"],prep,mass=MASS)
        enc.comparison.verify_trace(run,state)
        return run

    state = p["reset"]
    case = prep["cases"]["short"]
    cap = p["caps"]
    for phase,ticks in (("movement",64),("hold",16)):
        run=movement(state,case["target_q_rad"],case["target_tcp_m"],ticks)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=nominal["commissioning"][phase]["run"]["source_reference_sha256"]:
            raise ValueError("Different commissioning joint references")
        gates=src.parent.commissioning.MOTION_GATES
        if phase=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=src.parent.phase_handoff(run,gates,cap,p["design"]["mass_kg"])
        failures=[k for k in gates if not run["checks"][k]]
        failures.extend(k for k,v in (("requested_torque_nm",run["peak_requested_nm"]),("stress_pa",run["stress_pa"]),
                                      ("mass_kg",p["design"]["mass_kg"])) if v>cap[k])
        if bool(failures)!=(state is None):
            raise ValueError("Inconsistent release gate")
        out["commissioning"][phase]=dict(run=run,failures=failures)
        if state is None:
            return out
    out["release"]=state
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    rot,off=cube.adapter.frame(frame)
    for key,(goal,hist,train) in specs.items():
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
        row=out["tasks"][key]
        row.update(status="excluded",admission=gate,release_sha256=io.digest(state))
        if not gate["admitted"]:
            continue
        cmd=cube.adapter.predict(model,1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)["radial"]
        row.update(command_m=cmd,status="abstained")
        if cmd is None:
            continue
        ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        row.update(status="ik_failed",ik=ik)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        target=ik["retarget_q_rad"]
        for label,q,xyz in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
            row[label]=dowel.endpoint(arm,props,stock,q,xyz,p["design"]["mass_kg"],dict(donor,payload_kg=MASS))
        row["status"]="withheld_static"
        if not all(row[s]["eligible"] for s in ("start_static","target_static")):
            continue
        run=movement(state,target,goal,64)
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        checks.update(mass=row["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=cap["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=cap["stress_pa"])
        if set(checks)!=choice.panel.GATES:
            raise ValueError("Changed task gates")
        row.update(run=run,checks=checks,status="passed" if all(checks.values()) else "failed")
    return out


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
