"""Calibrate a sampled reference-demand gate on dedicated Cartesian axis jogs."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_guide_rail_section_schedule as study

io,source,sim,dev,gate = study.io,study.source,study.sim,study.dev,study.gate
TRAIN = dict(family="positive_axis_load_calibration",split="synthetic_calibration",jog_m=.030,ticks=32)
TASK = dict(family="spring_clip_tower",frame="robot_base",origin_mm=[425,190,58],pitch_z_mm=16,
            split="authored_evaluation",ticks=32)
METRICS = dict(torque_nm="peak_requested_nm",stress_pa="stress_pa",displacement_m="displacement_m")


def fit(rows):
    if len(rows) != 3 or [r["axis"] for r in rows] != list(range(3)):
        raise ValueError("Incomplete calibration roster")
    for r in rows:
        expected = (np.eye(3)[r["axis"]]*TRAIN["jog_m"]).tolist()
        if r["split"] != TRAIN["split"] or r["delta_m"] != expected or r["ticks"] != TRAIN["ticks"]:
            raise ValueError("Non-calibration row or unexpected jog")
        if not r["run"] or not r["run"]["checks"]["completed"]:
            return None
        if r["run"]["trace_sha256"] != io.digest(r["run"]["trace"]):
            raise ValueError("Changed calibration trace")
    offsets = {}
    for k,measure in METRICS.items():
        residuals = [r["run"][measure] - max(s[k] for s in r["forecast"]["samples"]) for r in rows]
        if not all(math.isfinite(x) for x in residuals):
            raise ValueError("Nonfinite calibration")
        offsets[k] = max(0., *residuals)
    body = dict(protocol=TRAIN,training_sha256=io.digest(rows),offsets=offsets,
                rule="Componentwise maximum of zero and the three measured actual-minus-prescribed peak residuals.")
    return dict(body=body,sha256=io.digest(body))


def adjusted(forecast,model):
    if io.digest(model["body"]) != model["sha256"]:
        raise ValueError("Changed calibrated gate")
    margins = {k:forecast["margins"][k]-model["body"]["offsets"][k] for k in METRICS}
    return dict(margins=margins,allow=all(math.isfinite(x) and x>=0 for x in margins.values()))


def audit():
    donor = io.pinned(source.NOMINAL)
    cable = io.pinned(gate.prior.CABLE)
    state = donor["release"]
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    prep = io.pinned(source.parent.PREP)
    if (geo.properties(arm) != donor["properties"] or tool != cable["tool_m"] or state != cable["release"]
            or donor["limits"] != prep["limits"] or donor["rates_hz"] != [32,256] or donor["payload_kg"] != gate.dynamics.loaded.MASS):
        raise ValueError("Different calibrated mechanism or controller")
    goals = [[v/1000 for v in TASK["origin_mm"]],[.425,.190,.074]]
    protocol = dict(task=TASK,goals_m=goals,training=TRAIN,policy_sha256=cable["model"]["sha256"],
                    design=donor["identity"],caps=donor["caps"],limits=donor["limits"],release_sha256=io.digest(state),
                    rates_hz=donor["rates_hz"],payload_kg=donor["payload_kg"])
    protocol_sha = io.digest(protocol)
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)

    def plan(command):
        return bc.solve_position(arm,command,state["q_rad"],.0001,[4.]*6,70,2700.)

    def measure(ik,goal):
        end = ik["retarget_q_rad"]
        forecast = gate.predict(arm,state,end,donor,32)
        run = gate.dynamics.movement(arm,stock,state,end,goal,32,donor["identity"]["inertia_kg_m2"],prep)
        return forecast,run

    training = []
    for axis,delta in enumerate(np.eye(3)*TRAIN["jog_m"]):
        goal = (tool+delta).tolist()
        ik = plan(goal)
        f,r = measure(ik,goal) if ik["position_status"]=="reached" and ik["within_joint_limits"] else (None,None)
        training.append(dict(axis=axis,split=TRAIN["split"],ticks=32,goal_m=goal,delta_m=delta.tolist(),ik=ik,forecast=f,run=r))
    model = fit(training)
    # Prior task archives below contribute only to evaluation exclusions and identity checks.
    control = io.pinned(study.CONTROL)
    drawer = io.pinned(gate.DRAWER)
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = gate.prior.history(donor,trained,matched,face,docs,cable)
    bank = gate.prior.rack.ferrule.append_history(bank,[dict(goal_m=t["goal_m"],tool_m=tool) for t in drawer["trials"]])
    if io.digest(bank) != control["history_sha256"]:
        raise ValueError("Changed task history")
    bank = gate.prior.rack.ferrule.append_history(bank,[dict(goal_m=g,tool_m=tool) for g in control["protocol"]["goals_m"]])
    diagonal = io.pinned(dev.replay.ADAPTER)["model"]
    axial = io.pinned(source.base.ADAPTER)["model"]
    all_train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+diagonal["body"]["added"]+cable["training_rows"]+training
    spacing = gate.prior.rack.separation(goals,bank,all_train)
    trials = []
    for goal in goals:
        delta = np.subtract(goal,tool)
        gap = min(math.dist(delta,r["delta_m"]) for r in all_train)
        status = "eligible" if all(s["eligible"] for s in spacing) else "excluded_fixture"
        if gap < dev.replay.policy.SPACING:
            status = "excluded_training"
        try:
            sim.axis.edge.reject_overlap(goal,tool,bank)
        except ValueError:
            status = "excluded_history"
        decision = ik = forecast = corrected = run = passed = None
        if status == "eligible":
            earlier = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                          docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            octant = sim.axis.learned.infer(earlier,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
            axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
            if axis is not octant and axis["command_m"] is not None:
                axis = dict(axis,branch="axis_augmented_linear")
            parent = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,dev.replay.policy.SPACING)
            decision = gate.prior.calibration.query(cable["model"],dev.replay.policy.extend(diagonal,parent,tool,goal),tool,goal)
            status = decision["status"]
            if decision["command_m"] is not None:
                ik = plan(decision["command_m"])
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    # Seal the two gate decisions before observing the comparison replay.
                    forecast = gate.predict(arm,state,ik["retarget_q_rad"],donor,32)
                    corrected = adjusted(forecast,model) if model else None
                    run = gate.dynamics.movement(arm,stock,state,ik["retarget_q_rad"],goal,32,donor["identity"]["inertia_kg_m2"],prep)
                    passed = (all(run["checks"].get(k) is True for k in source.base.GATES)
                              and run["stress_pa"] <= donor["caps"]["stress_pa"] and run["peak_requested_nm"] <= donor["caps"]["requested_torque_nm"]
                              and donor["identity"]["mass_kg"] <= donor["caps"]["mass_kg"])
                else:
                    status = "ik_failed"
        trials.append(dict(goal_m=goal,delta_train_gap_m=gap,request_status=status,decision=decision,ik=ik,forecast=forecast,
                           corrected=corrected,ungated_run=run,ungated_pass=passed,
                           original_label=gate.classify(forecast["allow"],passed) if forecast else "unscored",
                           calibrated_label=gate.classify(corrected["allow"],passed) if corrected else "unscored"))
    return dict(schema="daedalus.clip_tower_gate_calibration.v1",protocol=protocol,protocol_sha256=protocol_sha,
                sources=dict([study.CONTROL,gate.DRAWER,gate.prior.CABLE,source.NOMINAL,source.parent.PREP,dev.replay.ADAPTER]),
                historical_bank_sha256=io.digest(bank),goal_spacing=spacing,training=training,model=model,trials=trials,
                scope="Three authored calibration jogs; per-metric sample maxima are empirical offsets only. Two independent evaluation marks.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
