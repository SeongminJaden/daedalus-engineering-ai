"""Independent 2-mark × 2-deadline challenge of a frozen reference-demand gate."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_drawer_demand_gate as prior
from . import embodiment_bayonet_wall_commission_retime as dynamics

io, sim, source, dev = prior.io, prior.sim, prior.source, prior.dev
DRAWER = ("embodiment-drawer-demand-gate-v1.json","a71475f27bb9ab8b74fcf0595d768a57d3acc11a0afcd9b531205b8733f6c39d")
FIXTURE = dict(family="split_level_guide_rail", frame="robot_base", origin_mm=[435,228,42], vertical_pitch_mm=16)
CLOCKS = (16,32)


def predict(arm,state,target,donor,ticks):
    if ticks == 16:
        return prior.screen(arm,state,target,donor)
    if ticks != 32:
        raise ValueError("Unregistered clock")
    rotor = prior.rotor
    beam = rotor.loaded.replay.SCHEDULE.parent.beam.beam
    props = beam.section(arm)
    joints = arm.actuated_joints()
    elbow, = [i for i,j in enumerate(joints) if j.child == "forearm"]
    shoulder, = [i for i,j in enumerate(joints) if j.name == "j2_shoulder"]
    samples = []
    for i in range(33):
        q,v,a = rotor.loaded.reference([state["reference_q_rad"],target],[ticks],i)
        rigid = rotor.loaded.payload.torque(arm,q,v,a,donor["payload_kg"])
        tau = rotor.controller.compensate(rigid,a,shoulder,donor["identity"]["inertia_kg_m2"])
        r = beam.response(arm,props,(q,v,a),donor["payload_kg"],rigid,elbow)
        samples.append(dict(time_s=i/32,torque_nm=float(np.max(np.abs(tau))),stress_pa=r["peak_stress_pa"],
                            displacement_m=r["tip_displacement_m"]))
    caps = dict(torque_nm=donor["caps"]["requested_torque_nm"],stress_pa=donor["caps"]["stress_pa"],
                displacement_m=donor["limits"]["displacement_limit_m"])
    governing = {k:max(range(33),key=lambda i:samples[i][k]) for k in caps}
    margins = {k:v-samples[governing[k]][k] for k,v in caps.items()}
    return dict(samples=samples,governing=governing,margins=margins,allow=all(math.isfinite(x) and x>=0 for x in margins.values()))


def classify(allow,passed):
    return ("allowed_" if allow else "withheld_")+("passed" if passed else "failed")


def audit():
    drawer,cable,donor = map(io.pinned,(DRAWER,prior.CABLE,source.NOMINAL))
    goals = [[v/1000 for v in FIXTURE["origin_mm"]],[.435,.228,.058]]
    protocol = dict(fixture=FIXTURE,goals_m=goals,clocks=CLOCKS,parent=DRAWER,model_sha256=cable["model"]["sha256"],
                    identity=donor["identity"],release_sha256=io.digest(donor["release"]),caps=donor["caps"],
                    limits=donor["limits"],payload_kg=donor["payload_kg"],clock_hz=donor["rates_hz"],grid=33)
    seal = io.digest(protocol)
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = prior.history(donor,trained,matched,face,docs,cable)
    if (io.digest(bank) != drawer["history_sha256"] or protocol["release_sha256"] != drawer["protocol"]["release_sha256"]
            or protocol["caps"] != drawer["protocol"]["caps"] or protocol["limits"] != drawer["protocol"]["limits"]
            or drawer["protocol"]["model_sha256"] != protocol["model_sha256"] or protocol["identity"] != drawer["protocol"]["design"]
            or protocol["payload_kg"] != dynamics.loaded.MASS or protocol["clock_hz"] != [32,256]):
        raise ValueError("Different model, physical gates, history or release")
    bank = prior.rack.ferrule.append_history(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for t in drawer["trials"]])
    axial = io.pinned(source.base.ADAPTER)["model"]
    diagonal = io.pinned(dev.replay.ADAPTER)["model"]
    train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+diagonal["body"]["added"]+cable["training_rows"]
    spacing = prior.rack.separation(goals,bank,train)
    state = donor["release"]
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    if tool != cable["tool_m"] or geo.properties(arm) != donor["properties"]:
        raise ValueError("Different achieved FK or geometry")
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    prep = io.pinned(source.parent.PREP)
    if prep["limits"] != donor["limits"]:
        raise ValueError("Different integrator caps")
    trials = []
    counts = {k:0 for k in ("allowed_passed","allowed_failed","withheld_passed","withheld_failed","unscored")}
    for goal in goals:
        gap = min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in train)
        status = "eligible" if all(r["eligible"] for r in spacing) else "excluded_fixture"
        if gap < dev.replay.policy.SPACING:
            status = "excluded_training"
        if status == "eligible":
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
            except ValueError:
                status = "excluded_history"
        decision = ik = None
        if status == "eligible":
            earlier = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                       docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            octant = sim.axis.learned.infer(earlier,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
            axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
            if axis is not octant and axis["command_m"] is not None:
                axis = dict(axis,branch="axis_augmented_linear")
            old = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,dev.replay.policy.SPACING)
            decision = prior.calibration.query(cable["model"],dev.replay.policy.extend(diagonal,old,tool,goal),tool,goal)
            status = decision["status"]
            if decision["command_m"] is not None:
                ik = bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
                    status = "ik_failed"
        for ticks in CLOCKS:
            forecast = run = None
            label = "unscored"
            actual = None
            if status == "issued":
                forecast = predict(arm,state,ik["retarget_q_rad"],donor,ticks)
                run = dynamics.movement(arm,measure,state,ik["retarget_q_rad"],goal,ticks,donor["identity"]["inertia_kg_m2"],prep)
                # These six gates belong to task marks. The two additional commissioning
                # diagnostics returned by movement are retained in the raw record.
                actual = (all(run["checks"].get(k) is True for k in source.base.GATES)
                          and run["peak_requested_nm"] <= donor["caps"]["requested_torque_nm"]
                          and run["stress_pa"] <= donor["caps"]["stress_pa"] and donor["identity"]["mass_kg"] <= donor["caps"]["mass_kg"])
                label = classify(forecast["allow"],actual)
            counts[label] += 1
            trials.append(dict(goal_m=goal,ticks=ticks,request_status=status,decision=decision,delta_gap_m=gap,
                               ik=ik,forecast=forecast,ungated_run=run,ungated_pass=actual,classification=label))
    positives = counts["allowed_passed"]+counts["withheld_passed"]
    return dict(schema="daedalus.guide_rail_gate_test.v1",sources=dict([DRAWER,prior.CABLE,source.NOMINAL,source.parent.PREP]),
                protocol=protocol,protocol_sha256=seal,history_sha256=io.digest(bank),goal_spacing=spacing,trials=trials,
                counts=counts,measured_feasible=positives,false_withholding_rate=counts["withheld_passed"]/positives if positives else None,
                required=4,scope="Two independent targets, two fixed schedules at each. Forecast presumes exact joint tracking. "
                "Each ungated simulated outcome scores the corresponding gate decision.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
