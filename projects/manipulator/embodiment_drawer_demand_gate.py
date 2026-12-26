"""Prospective screening of issued drawer-datum commands with a prescribed-motion model."""
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cable_comb_calibration as calibration
from . import embodiment_lateral_rotor_transfer as rotor

io, sim, source, dev, rack = calibration.io, calibration.sim, calibration.source, calibration.dev, calibration.rack
CABLE = ("embodiment-cable-comb-calibration-v1.json",
         "ee382ca9c7f3725ccb5b80cfcb88f88c0e8ebb4c4cf5742cf4273959d5e39c69")
FIXTURE = dict(family="service_drawer_gauge", origin_mm=[465,222,65], pitch_x_mm=14, frame="robot_base")
TICKS = 16


def screen(arm, state, end, donor):
    beam = rotor.loaded.replay.SCHEDULE.parent.beam.beam
    props = beam.section(arm)
    joints = arm.actuated_joints()
    shoulder, = [i for i,j in enumerate(joints) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(joints) if j.child == "forearm"]
    samples = []
    for i in range(2*TICKS+1):
        q,v,a = rotor.loaded.reference([state["reference_q_rad"],end],[TICKS],i/2)
        rigid = rotor.loaded.payload.torque(arm,q,v,a,donor["payload_kg"])
        demand = rotor.controller.compensate(rigid,a,shoulder,donor["identity"]["inertia_kg_m2"])
        response = beam.response(arm,props,(q,v,a),donor["payload_kg"],rigid,elbow)
        samples.append(dict(time_s=i/64,torque_nm=float(np.max(np.abs(demand))),
                            stress_pa=response["peak_stress_pa"],displacement_m=response["tip_displacement_m"]))
    limits = dict(torque_nm=donor["caps"]["requested_torque_nm"],stress_pa=donor["caps"]["stress_pa"],
                  displacement_m=donor["limits"]["displacement_limit_m"])
    governing = {key:max(range(len(samples)),key=lambda i:samples[i][key]) for key in limits}
    margins = {key:limit-samples[governing[key]][key] for key,limit in limits.items()}
    return dict(samples=samples,governing=governing,margins=margins,allow=all(math.isfinite(v) and v>=0 for v in margins.values()))


def history(donor, trained, matched, face, docs, cable):
    rack_doc = io.pinned(calibration.RACK)
    bank = source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(source.base.adapter.EVALUATION))
    terminal = io.pinned(rack.ferrule.previous.FIRST)
    items = donor["legs"]+[r["outcome"] for r in io.pinned(dev.replay.policy.DOWEL)["trials"]]+io.pinned(dev.ASPECT)["legs"]
    items.extend(r for c in terminal["cases"].values() for r in c["trials"])
    items.extend(c["second"] for c in io.pinned(rack.ferrule.SEQUENCE)["cases"].values())
    items.extend(r for c in io.pinned(rack.FERRULE)["cases"].values() for r in c["legs"])
    rows = [dict(goal_m=r["goal_m"],tool_m=r.get("tool_m")) for r in items]
    cartridge = io.pinned(rack.ferrule.previous.transfer.CHOICE)
    rows.extend(dict(goal_m=g,tool_m=c["achieved_tool_m"]) for c in terminal["cases"].values() for g in cartridge["goals_m"])
    rows.extend(dict(goal_m=r["policy"]["goal_m"],tool_m=r["policy"].get("tool_m")) for c in rack_doc["cases"].values() for r in c["legs"])
    bank = rack.ferrule.append_history(bank,rows)
    if io.digest(bank) != cable["historical_bank_sha256"]:
        raise ValueError("Different historical bank")
    return rack.ferrule.append_history(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for t in cable["trials"]])


def audit():
    cable = io.pinned(CABLE)
    donor = io.pinned(source.NOMINAL)
    goals = [[(FIXTURE["origin_mm"][0]+i*FIXTURE["pitch_x_mm"])/1000,.222,.065] for i in range(2)]
    protocol = dict(fixture=FIXTURE,goals_m=goals,model_sha256=cable["model"]["sha256"],design=donor["identity"],
                    ticks=TICKS,clock_hz=donor["rates_hz"],samples=33,caps=donor["caps"],limits=donor["limits"],
                    release_sha256=io.digest(donor["release"]),payload_kg=donor["payload_kg"],historical_spacing_m=.020)
    seal = io.digest(protocol)
    diagonal = io.pinned(dev.replay.ADAPTER)["model"]
    axial = io.pinned(source.base.ADAPTER)["model"]
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = history(donor,trained,matched,face,docs,cable)
    all_train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+diagonal["body"]["added"]+cable["training_rows"]
    state = donor["release"]
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    model = cable["model"]
    if (cable["release"] != state or cable["tool_m"] != tool or donor["properties"] != geo.properties(arm)
            or model["sha256"] != io.digest(model["body"]) or model["body"]["training_sha256"] != io.digest(cable["training_rows"])
            or model["body"]["parent_sha256"] != diagonal["sha256"] or diagonal["body"]["parent_sha256"] != axial["sha256"]
            or io.digest(trained["model"]) != axial["body"]["parent_sha256"] or donor["rates_hz"] != [32,256]
            or donor["payload_kg"] != rotor.loaded.MASS):
        raise ValueError("Changed frozen model, plant or release")
    goal_spacing = rack.separation(goals,bank,all_train)
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    trials = []
    for goal in goals:
        delta = np.subtract(goal,tool)
        gap = min(math.dist(delta,r["delta_m"]) for r in all_train)
        trial = dict(goal_m=goal,delta_gap_m=gap,decision=None,ik=None,screen=None,baseline_run=None,
                     baseline_result=None,gated_status=None,classification=None)
        status = "eligible" if all(r["eligible"] for r in goal_spacing) else "excluded_fixture"
        if gap < dev.replay.policy.SPACING:
            status = "excluded_training"
        if status == "eligible":
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
            except ValueError:
                status = "excluded_history"
        if status == "eligible":
            old = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                        docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            octant = sim.axis.learned.infer(old,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
            axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
            if axis is not octant and axis["command_m"] is not None:
                axis = dict(axis,branch="axis_augmented_linear")
            old = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,dev.replay.policy.SPACING)
            decision = calibration.query(model,dev.replay.policy.extend(diagonal,old,tool,goal),tool,goal)
            trial["decision"] = decision
            status = decision["status"]
            if decision["command_m"] is not None:
                ik = bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                trial["ik"] = ik
                status = "ik_failed"
                if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                    forecast = screen(arm,state,ik["retarget_q_rad"],donor)
                    trial["screen"] = forecast
                    # Ungated comparison measures outcomes even for rejected commands.
                    inertia = donor["identity"]["inertia_kg_m2"]
                    run = rotor.replay(arm,measure,state,ik["retarget_q_rad"],goal,donor["limits"],inertia,inertia)
                    result = source.base.disposition(run,state,donor["identity"],donor["caps"])
                    status = result["status"]
                    trial.update(baseline_run=run,baseline_result=result,
                                 gated_status=status if forecast["allow"] else "withheld",
                                 classification=("allowed_" if forecast["allow"] else "withheld_")+status)
        trial.update(baseline_status=status)
        if trial["gated_status"] is None:
            trial["gated_status"] = status
        trials.append(trial)
    return dict(schema="daedalus.drawer_demand_gate.v1",sources=dict([CABLE,source.NOMINAL,dev.replay.ADAPTER,calibration.RACK]),
                protocol=protocol,protocol_sha256=seal,goal_spacing=goal_spacing,release=state,history_sha256=io.digest(bank),
                trials=trials,scope="Synthetic independent marks. Predictor assumes exact reference tracking; feedback, tracking error and swept stock are outside its forecast.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
