"""Eight additional control ticks at the achieved endpoint of the 32-tick carton move."""
import json
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_carton_retime as timing

SOURCE = ("embodiment-frame-carton-retime-v1.json","02253358d193ea660ff79bedb57d4c7e226155873fe9420a617c58cebb224cd3")
HOLD = 8
io = timing.io


def handoff(move, base):
    reg = move["registration"]
    run = move["run"]
    control = timing.score(run,base,32)
    if (io.digest(reg)!=move["registration_sha256"] or control!=move["candidate"] or
            {k for k,v in control["checks"].items() if not v}!={"tracking"} or
            control["final_reference"]!=reg["target_q_rad"] or run["stop"] is not None or
            run["beam"][-1]["tick"]!=32 or run["beam"][-1]["side"]!="incoming"):
        raise ValueError("Ineligible or unverified terminal sample")
    return {k:run["trace"][-1][k] for k in base["start"]}


def assess(run,state,move):
    reg = move["registration"]
    trace = run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or run["ticks"]!=HOLD or
            any(trace[0][k]!=v for k,v in state.items()) or
            trace[0]["error_m"]!=move["candidate"]["final_error_m"] or
            any(r["reference_q_rad"]!=state["reference_q_rad"] for r in trace) or
            run["beam"][0]["side"]!="outgoing" or run["beam"][0]["tick"]!=0 or
            (run["checks"]["completed"] and trace[-1]["tick"]!=HOLD)):
        raise ValueError("Discontinuous or invalid hold")
    movement = move["candidate"]
    peaks = {k:max(movement[k],run[k]) for k in ("stress_pa","displacement_m","peak_requested_nm")}
    gates = {k:v and (movement["checks"][k] if k!="tracking" else True)
             for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    gates.update(mass=movement["checks"]["mass"],torque_budget=peaks["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                 stress_budget=peaks["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(gates)!=set(movement["checks"]):
        raise ValueError("Changed gate roster")
    return dict(checks=gates,passed=all(v is True for v in gates.values()),**peaks,
                min_gap_mm=min(movement["min_gap_mm"],run["min_gap_mm"]),
                clipped_commands=movement["clipped_commands"]+run["clipped_commands"],
                error_at_24_ticks_m=movement["error_at_24_ticks_m"],error_at_32_ticks_m=movement["final_error_m"],
                error_at_40_ticks_m=trace[-1]["error_m"] if run["checks"]["completed"] else None)


def report():
    prior = timing.prior
    src = prior.seq.prior.replay.source
    refs = (SOURCE,timing.SOURCE,src.NOMINAL,src.parent.PREP)
    move,base,donor,prep = map(io.pinned,refs)
    reg = move["registration"]
    if (list(reg["source"])!=list(timing.SOURCE) or donor["identity"]!=reg["design"] or
            donor["limits"]!=prep["limits"] or reg["limits"]!=prep["limits"] or
            reg["payload_kg"]!=prior.seq.selection.timing.loaded.MASS or reg["rates_hz"]!=[32,256]):
        raise ValueError("Unmatched plant, controller or source")
    state = handoff(move,base)
    plan = dict(source=SOURCE,source_trace=move["run"]["trace_sha256"],state_sha256=io.digest(state),
                hold_ticks=HOLD,release_tick=32+HOLD,held_reference=state["reference_q_rad"],
                frozen_model=reg["model"],goal_m=reg["goal_m"],schedule="one terminal hold, no retry")
    seal = io.digest(plan)
    src = prior.seq.prior.static.dowel
    geo,bc=src.sim.source.transfer.wall,src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm)!=donor["properties"]:
        raise ValueError("Changed assembly")
    stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=prior.seq.selection.timing.movement(arm,stock,state,state["reference_q_rad"],reg["goal_m"],
                                             HOLD,donor["identity"]["inertia_kg_m2"],prep)
    result=assess(run,state,move)
    return dict(schema="daedalus.frame_carton_settle.v1",sources=dict(refs),plan=plan,plan_sha256=seal,
                old_deadline_passed=move["candidate"]["passed"],hold_start=state,hold_run=run,aggregate=result,
                qualified_end={k:run["trace"][-1][k] for k in state} if result["passed"] else None,
                scope="Exploratory extension on reused task. Tracking tested at each declared deadline; "
                      "movement incoming and hold outgoing beam samples both retained. Fixed nominal mass blockage.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
