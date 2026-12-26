"""Geometry-selected replacement for the excluded bushing plate; frozen gate test."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bushing_plate_gate as parent

io, sim, gate, dev, source = parent.io, parent.sim, parent.gate, parent.dev, parent.source
EXCLUDED = ("embodiment-bushing-plate-gate-v1.json", "d4eabcdbed0932c698b07d6c55058ae6a2424218e502f3c0d953bf1d924c0dee")
GRID = dict(pitch_mm=25, lateral_indices=[-2, -1, 0, 1, 2], order="squared radius, descending x, ascending y")
TASK = dict(family="offset_bore_plate", frame="robot_base", ticks=32, split="geometry_selected_prospective",
            source_fixture=EXCLUDED, grid=GRID, initialization="independent commissioned release per mark")


def select(goals, bank, training, tools):
    candidates = []
    indices = GRID["lateral_indices"]
    for x, y in sorted(((i, j) for i in indices for j in indices if i or j),
                       key=lambda ij: (sum(v*v for v in ij), -ij[0], ij[1])):
        offset = np.array([x, y, 0]) * GRID["pitch_mm"] / 1000
        targets = [(np.array(g) + offset).tolist() for g in goals]
        spacing = gate.prior.rack.separation(targets, bank, training)
        rows = []
        for tool in tools:
            for target in targets:
                gap = min(math.dist(np.subtract(target, tool), r["delta_m"]) for r in training)
                try:
                    sim.axis.edge.reject_overlap(target, tool, bank)
                    overlap = False
                except ValueError:
                    overlap = True
                rows.append(dict(gap_m=gap, overlap=overlap))
        eligible = all(s["eligible"] for s in spacing) and all(
            r["gap_m"] >= dev.replay.policy.SPACING and not r["overlap"] for r in rows)
        candidates.append(dict(index=[x,y], goals_m=targets, spacing=spacing, requests=rows, eligible=eligible))
    return candidates, next((r for r in candidates if r["eligible"]), None)


def excluded_input(path):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != EXCLUDED[1]:
        raise ValueError("Changed excluded fixture")
    return json.loads(raw)


def audit(excluded_path):
    old = excluded_input(excluded_path)
    donors = list(map(io.pinned, (source.NOMINAL, dev.ASPECT)))
    calibrated, clip, rail, drawer, cable, prep = map(io.pinned, (
        parent.CALIBRATION, parent.aspect.PRIOR, parent.aspect.RAIL, gate.DRAWER, gate.prior.CABLE, source.parent.PREP))
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    axial, diagonal = [io.pinned(ref)["model"] for ref in (source.base.ADAPTER, dev.replay.ADAPTER)]
    training = (trained["train_rows"] + axial["body"]["synthetic_equivalents"] + diagonal["body"]["added"]
                + cable["training_rows"] + clip["training"] + calibrated["training"])
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arms = [geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(d["section_mm"])) for d in donors]
    tools = [forward_kinematics(a,d["release"]["q_rad"]).tool_position().tolist() for a,d in zip(arms,donors,strict=True)]
    bank = gate.prior.history(donors[0], trained, matched, face, docs, cable)
    append = gate.prior.rack.ferrule.append_history
    bank = append(bank, [dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for doc in (drawer,clip) for t in doc["trials"]])
    bank = append(bank, [dict(goal_m=g,tool_m=t) for t in tools for g in rail["goals_m"]])
    if io.digest(bank) != old["history_sha256"]:
        raise ValueError("Changed historical geometry")
    previous = old["protocol"]
    bank = append(bank, [dict(goal_m=g,tool_m=t) for t in tools for g in previous["goals_m"]])
    roster, chosen = select(previous["goals_m"], bank, training, tools)
    protocol = dict(task=TASK, prior_protocol_sha256=old["protocol_sha256"], selection_sha256=io.digest(roster),
                    history_sha256=io.digest(bank), training_sha256=io.digest(training), goals_m=chosen["goals_m"] if chosen else None,
                    designs=previous["designs"], models=previous["models"], policy_sha256=previous["policy_sha256"],
                    caps=previous["caps"], limits=previous["limits"], rates_hz=[32,256], payload_kg=gate.dynamics.loaded.MASS)
    seal = io.digest(protocol)
    trials = []
    if chosen:
        for section, donor, arm, tool in zip(parent.aspect.SECTIONS, donors, arms, tools, strict=True):
            release = donor["release"]
            if (dict(identity=donor["identity"], release_sha256=io.digest(release)) != protocol["designs"][section]
                    or geo.properties(arm) != donor["properties"] or donor["rates_hz"] != protocol["rates_hz"]
                    or donor["payload_kg"] != protocol["payload_kg"] or donor["caps"] != protocol["caps"]
                    or donor["limits"] != prep["limits"] or donor["limits"] != protocol["limits"]
                    or calibrated["models"][section]["sha256"] != protocol["models"][section]
                    or cable["model"]["sha256"] != protocol["policy_sha256"]):
                raise ValueError("Changed design or frozen protocol")
            stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            for target in chosen["goals_m"]:
                decision = parent.query(docs, trained, axial, diagonal, cable["model"], tool, target)
                status = decision["status"]
                ik = forecast = run = None
                corrected = {}
                if decision["command_m"] is not None:
                    ik = bc.solve_position(arm,decision["command_m"],release["q_rad"],.0001,[4.]*6,70,2700.)
                    if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                        end = ik["retarget_q_rad"]
                        forecast = gate.predict(arm,release,end,donor,TASK["ticks"])
                        corrected = {s: parent.cal.adjusted(forecast,m) for s,m in calibrated["models"].items()}
                        run = gate.dynamics.movement(arm,stock,release,end,target,TASK["ticks"],donor["identity"]["inertia_kg_m2"],prep)
                    else:
                        status = "ik_failed"
                mark = parent.cal.study.mark(target,status,forecast,run,donor)
                assessment = parent.aspect.assess(mark,calibrated["models"])
                if any(assessment["predictions"][s] != c["allow"] for s,c in corrected.items()):
                    raise ValueError("Changed forecast after replay")
                trials.append(dict(section=section, decision=decision, ik=ik, forecast=forecast, ungated_run=run, assessment=assessment))
    return dict(schema="daedalus.offset_bore_gate.v1",protocol=protocol,protocol_sha256=seal,roster=roster,trials=trials,
                counts={s:dict(Counter(r["assessment"]["labels"][s] for r in trials)) for s in ("original",*parent.aspect.SECTIONS)})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("excluded_report")
    print(io.io.prior.encoded(audit(parser.parse_args().excluded_report)),end="")
