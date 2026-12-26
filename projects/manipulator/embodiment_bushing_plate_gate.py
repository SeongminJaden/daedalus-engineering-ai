"""Prospective two-bore plate challenge of sealed demand corrections."""
from collections import Counter
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_aspect_gate_calibration as aspect

cal = aspect.calibration
io, source, sim, dev, gate = cal.io, cal.source, cal.sim, cal.dev, cal.gate
CALIBRATION = ("embodiment-aspect-gate-calibration-v1.json", "2140c7e41e491944b27e0af5f4b6afad5b08f22f410dda6900d2275a29c8e6f7")
TASK = dict(family="bushing_plate_bore_centres", origin_mm=[420, 206, 50], pitch_z_mm=20,
            ticks=32, frame="robot_base", split="new_authored_geometry", initialization="independent achieved release per mark")


def query(docs, trained, axial, diagonal, cable, tool, goal):
    original = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                    docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"], tool, goal)
    octant = sim.axis.learned.infer(original, docs[sim.axis.learned.ARCHIVE.name]["model"], tool, goal)
    axis = sim.axis.learned.infer(octant, docs[sim.axis.ARCHIVE.name]["model"], tool, goal)
    if axis is not octant and axis["command_m"] is not None:
        axis = dict(axis, branch="axis_augmented_linear")
    parent = source.base.adapter.query(axial, sim.cube.extend(axis, trained["model"], tool, goal),
                                       tool, goal, dev.replay.policy.SPACING)
    return gate.prior.calibration.query(cable, dev.replay.policy.extend(diagonal, parent, tool, goal), tool, goal)


def audit():
    calibrated, clip, rail, drawer, cable, prep = map(io.pinned, (
        CALIBRATION, aspect.PRIOR, aspect.RAIL, gate.DRAWER, gate.prior.CABLE, source.parent.PREP))
    donors = list(map(io.pinned, (source.NOMINAL, dev.ASPECT)))
    goals = [[v / 1000 for v in TASK["origin_mm"]], [v / 1000 for v in
             [*TASK["origin_mm"][:2], TASK["origin_mm"][2] + TASK["pitch_z_mm"]]]]
    protocol = dict(task=TASK, goals_m=goals, designs=calibrated["designs"], caps=calibrated["caps"],
                    limits=prep["limits"], models={s: m["sha256"] for s, m in calibrated["models"].items()},
                    policy_sha256=calibrated["policy_sha256"], sources=dict([CALIBRATION, aspect.PRIOR, aspect.RAIL,
                    gate.DRAWER, gate.prior.CABLE, source.parent.PREP, source.NOMINAL, dev.ASPECT, dev.replay.ADAPTER, source.base.ADAPTER]))
    seal = io.digest(protocol)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    bank = gate.prior.history(donors[0], trained, matched, face, docs, cable)
    if io.digest(bank) != drawer["history_sha256"] or cable["model"]["sha256"] != protocol["policy_sha256"]:
        raise ValueError("History or policy mismatch")
    bank = gate.prior.rack.ferrule.append_history(bank, [dict(goal_m=t["goal_m"], tool_m=cable["tool_m"])
             for doc in (drawer, clip) for t in doc["trials"]])
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arms = [geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(d["section_mm"])) for d in donors]
    tools = [forward_kinematics(a, d["release"]["q_rad"]).tool_position().tolist() for a, d in zip(arms, donors, strict=True)]
    bank = gate.prior.rack.ferrule.append_history(bank, [dict(goal_m=g, tool_m=t) for t in tools for g in rail["goals_m"]])
    axial, diagonal = [io.pinned(ref)["model"] for ref in (source.base.ADAPTER, dev.replay.ADAPTER)]
    train = (trained["train_rows"] + axial["body"]["synthetic_equivalents"] + diagonal["body"]["added"]
             + cable["training_rows"] + clip["training"] + calibrated["training"])
    spacing = gate.prior.rack.separation(goals, bank, train)
    rows = []
    for name, donor, arm, tool in zip(aspect.SECTIONS, donors, arms, tools, strict=True):
        state = donor["release"]
        if (geo.properties(arm) != donor["properties"] or protocol["designs"][name] != dict(
                identity=donor["identity"], release_sha256=io.digest(state)) or donor["caps"] != protocol["caps"]
                or donor["limits"] != prep["limits"] or donor["payload_kg"] != gate.dynamics.loaded.MASS
                or donor["rates_hz"] != [32, 256]):
            raise ValueError("Different achieved state or physical model")
        stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for goal in goals:
            gap = min(math.dist(np.subtract(goal, tool), r["delta_m"]) for r in train)
            status = "eligible" if all(r["eligible"] for r in spacing) else "excluded_fixture"
            if gap < dev.replay.policy.SPACING:
                status = "excluded_training"
            try:
                sim.axis.edge.reject_overlap(goal, tool, bank)
            except ValueError:
                status = "excluded_history"
            decision = ik = forecast = run = None
            corrected = {}
            if status == "eligible":
                decision = query(docs, trained, axial, diagonal, cable["model"], tool, goal)
                status = decision["status"]
                if decision["command_m"] is not None:
                    ik = bc.solve_position(arm, decision["command_m"], state["q_rad"], .0001, [4.] * 6, 70, 2700.)
                    if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
                        status = "ik_failed"
            if status == "issued":
                end = ik["retarget_q_rad"]
                forecast = gate.predict(arm, state, end, donor, TASK["ticks"])
                corrected = {s: cal.adjusted(forecast, m) for s, m in calibrated["models"].items()}
                run = gate.dynamics.movement(arm, stock, state, end, goal, TASK["ticks"], donor["identity"]["inertia_kg_m2"], prep)
            mark = cal.study.mark(goal, status, forecast, run, donor)
            assessment = aspect.assess(mark, calibrated["models"])
            if any(assessment["predictions"][s] != value["allow"] for s, value in corrected.items()):
                raise ValueError("Gate changed after replay")
            rows.append(dict(section=name, tool_m=tool, training_delta_gap_m=gap, decision=decision, ik=ik,
                             forecast=forecast, ungated_run=run, assessment=assessment))
    return dict(schema="daedalus.bushing_plate_gate.v1", protocol=protocol, protocol_sha256=seal,
                history_sha256=io.digest(bank), spacing=spacing, rows=rows, counts={
                    gate_id: dict(Counter(r["assessment"]["labels"][gate_id] for r in rows))
                    for gate_id in ("original", *aspect.SECTIONS)})


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
