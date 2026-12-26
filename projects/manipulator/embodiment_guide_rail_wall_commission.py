"""Commission the 3.66 mm section before its first guide-rail request."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_guide_rail_wall_replay as replay
from .embodiment_bushing_plate_gate import query

io,sim,source,gate = replay.io,replay.sim,replay.source,replay.gate
PARENT = ("embodiment-guide-rail-wall-replay-v1.json","a30114e35e095bfbc1655e7da341104fcf9fdb1dacecac62b8f7cf6724a4e847")
SECTION = (40,80,3.66)


def mark(arm,stock,state,proto,donor,prep,rail,identity):
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    drawer,cable,axial,diagonal = map(io.pinned,(gate.DRAWER,gate.prior.CABLE,source.base.ADAPTER,replay.guide.dev.replay.ADAPTER))
    bank = gate.prior.history(donor,trained,matched,face,docs,cable)
    if io.digest(bank) != drawer["history_sha256"] or cable["model"]["sha256"] != proto["policy_sha256"]:
        raise ValueError("Changed exclusion history or policy")
    bank = gate.prior.rack.ferrule.append_history(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for t in drawer["trials"]])
    if io.digest(bank) != rail["history_sha256"]:
        raise ValueError("Guide-rail history mismatch")
    train = trained["train_rows"]+axial["model"]["body"]["synthetic_equivalents"]+diagonal["model"]["body"]["added"]+cable["training_rows"]
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal = proto["goal_m"]
    gap = min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in train)
    eligible = all(r["eligible"] for r in rail["goal_spacing"]) and gap >= replay.guide.dev.replay.policy.SPACING
    try:
        sim.axis.edge.reject_overlap(goal,tool,bank)
    except ValueError:
        eligible = False
    status = "excluded"
    decision = ik = forecast = run = None
    if eligible:
        decision = query(docs,trained,axial["model"],diagonal["model"],cable["model"],tool,goal)
        status = decision["status"]
        if decision["command_m"] is not None:
            ik = sim.source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                end = ik["retarget_q_rad"]
                forecast = gate.predict(arm,state,end,dict(donor,identity=identity),32)
                if forecast["allow"]:
                    run = gate.dynamics.movement(arm,stock,state,end,goal,32,identity["inertia_kg_m2"],prep)
                else:
                    status = "forecast_withheld"
            else:
                status = "ik_failed"
    m = replay.guide.mark(goal,status,forecast,run,dict(donor,release=state,identity=identity))
    return dict(assessment=m,tool_m=tool,training_gap_m=gap,decision=decision,ik=ik,forecast=forecast,run=run)


def audit():
    parent,donor,prep,rail = map(io.pinned,(PARENT,source.NOMINAL,source.parent.PREP,replay.guide.CONTROL))
    proto = parent["protocol"]
    common, = [r for r in parent["rows"] if tuple(r["section_mm"])==SECTION]
    nominal, = [r for r in parent["rows"] if r["offset_mm"]==0]
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),SECTION)
    props = geo.properties(arm)
    identity = dict(donor["identity"],mass_kg=common["mass_kg"],arm_sha256=props["design_sha256"])
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    target = prep["cases"]["short"]
    state = {k:donor["commissioning"]["movement"]["trace"][0][k] for k in source.base.STATE}
    if (props != common["properties"] or state["q_rad"] != target["start_q_rad"] or state["qd_rad_s"] != [0.]*6
            or state["reference_q_rad"] != state["q_rad"] or prep["limits"] != proto["limits"]
            or donor["caps"] != proto["caps"] or prep["payload_kg"] != gate.dynamics.loaded.MASS
            or [prep["control_hz"],prep["plant_hz"]] != proto["rates_hz"]
            or forward_kinematics(arm,target["target_q_rad"]).tool_position().tolist() != target["target_tcp_m"]):
        raise ValueError("Commissioning mechanism, reset or protocol mismatch")
    phases = {}
    gates = source.parent.commissioning.MOTION_GATES
    for phase_name,ticks,checks in (("movement",64,gates),("hold",16,(*gates,"terminal_joint","terminal_speed","tracking"))):
        phases[phase_name] = None
        if state is None:
            continue
        phase = source.parent.commissioning.phase(arm,stock,state,target["target_q_rad"],target["target_tcp_m"],ticks,
                                                  identity["inertia_kg_m2"],prep)
        if any(phase["trace"][0][k] != v for k,v in state.items()):
            raise ValueError("Broken handoff")
        refs = donor["commissioning"][phase_name]["trace"]
        if any(r["reference_q_rad"] != donor_row["reference_q_rad"] for r,donor_row in zip(phase["trace"],refs)):
            raise ValueError("Reference differs")
        if phase["checks"]["completed"] and phase["source_reference_sha256"] != donor["commissioning"][phase_name]["source_reference_sha256"]:
            raise ValueError("Changed full commissioning reference")
        phases[phase_name] = phase
        state = source.parent.phase_handoff(phase,checks,proto["caps"],identity["mass_kg"])
    leg = mark(arm,stock,state,proto,donor,prep,rail,identity) if state is not None else None
    controls = {k:dict(stress_pa=r["run"]["stress_pa"],requested_nm=r["run"]["peak_requested_nm"],
                       error_m=r["run"]["trace"][-1]["error_m"],passed=r["passed"],trace_sha256=r["run"]["trace_sha256"])
                for k,r in (("nominal_own_release",nominal),("changed_common_start",common))}
    return dict(schema="daedalus.guide_rail_wall_commission.v1",sources=dict([PARENT,source.NOMINAL,source.parent.PREP,
                replay.guide.CONTROL,gate.DRAWER,gate.prior.CABLE,source.base.ADAPTER,replay.guide.dev.replay.ADAPTER]),
                section_mm=SECTION,identity=identity,protocol=proto,phases=phases,release=state,release_sha256=io.digest(state) if state else None,
                controls=controls,leg=leg,mark_status=leg["assessment"]["request_status"] if leg else "blocked_commissioning",
                scope="Single 125 g synthetic changed section with its own commissioning. Same first guide-rail goal, policy, "
                      "gains and gates; requery and solve IK at the achieved release. No suffix tested.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
