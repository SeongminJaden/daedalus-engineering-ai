"""Closed-loop ordered dowel task from the selected short arm's commissioned release."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer
from . import embodiment_frame_dowel_screen as static
from . import embodiment_dowel_gauge_replay as replay

SCREEN=("embodiment-frame-dowel-screen-v1.json","eea9b73d27c92df6cf46baeb24ba999640d08067e63fc95a027392c1311fecaf")
CONTROL=("embodiment-dowel-gauge-replay-v1.json","cca6c10c3283863a50ef115b286485fe4815803dd1b07ada0f708c0ab2ea4e07")
io,sim=replay.io,replay.sim


def audit():
    screen,control,fixture,donor,frozen=(io.pinned(s) for s in (SCREEN,CONTROL,static.FIXTURE,replay.source.NOMINAL,static.MODEL))
    state=replay.check_release(fixture,donor)
    if (screen["minimum_mass_static"]!={"radial":"short","hull":"short"} or
            control["protocol_sha256"]!=io.digest(control["protocol"]) or
            control["protocol"]["release_sha256"]!=io.digest(state) or donor["caps"]!=screen["caps"] or
            frozen["model"]["sha256"]!=screen["model"] or donor["rates_hz"]!=[32,256]
            or donor["payload_kg"]!=screen["payload_kg"] or screen["payload_kg"]!=replay.source.parent.commissioning.loaded.MASS):
        raise ValueError("Changed release, model or physical protocol")
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    docs={k:io.pinned((k,v)) for k,v in face["sources"].items()}
    parent=io.pinned(replay.source.base.ADAPTER)
    bank=replay.source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(replay.source.base.adapter.EVALUATION))
    old=sim.axis.edge.exclusions([dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in donor["legs"]])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,old,strict=True)]
    lessons,_=static.adapter.load(static.adapter.fmt.ROOT,static.adapter.TRAIN,"source_teacher_sha256")
    bank_rows=trained["train_rows"]+parent["model"]["body"]["synthetic_equivalents"]+lessons
    if io.digest(bank)!=control["protocol"]["history_sha256"]:
        raise ValueError("Different exclusion history")
    bc,wall=sim.source.radial.bc,sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if wall.properties(arm)!=donor["properties"] or donor["identity"]["arm_sha256"]!=screen["cases"][0]["design"]:
        raise ValueError("Different plant")
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    fs=screen["frame"]
    rot,off=static.adapter.frame(fs)
    states={k:state for k in ("hull","radial")}
    legs=[]
    for goal in fixture["goals_m"]:
        cache={}
        decisions={}
        for label,s in list(states.items()):
            status="blocked_predecessor"
            key=cmd=gaps=None
            states[label]=None
            if s is not None:
                tool=forward_kinematics(arm,s["q_rad"]).tool_position()
                goal_gap=min(math.dist(goal,r["goal_m"]) for r in bank_rows)
                delta_gap=min(math.dist(np.asarray(goal)-tool,r["delta_m"]) for r in bank_rows)
                gaps=dict(goal_m=goal_gap,delta_m=delta_gap)
                try:
                    sim.axis.edge.reject_overlap(goal,tool.tolist(),bank)
                    status="excluded_training" if min(gaps.values())<sim.cube.SPACING_M else "admitted"
                except ValueError:
                    status="excluded_history"
                if status=="admitted":
                    cmd=static.adapter.predict(frozen["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.asarray(goal)-off)),fs)[label]
                    status="abstained"
                    if cmd is not None:
                        key=io.digest([donor["identity"],s,goal,cmd])
                        if key not in cache:
                            w=sim.rail.edge.execute(arm,s,goal,dict(command_m=cmd),stock,donor["identity"]["inertia_kg_m2"],donor["limits"])
                            r=replay.source.base.disposition(w["run"],s,donor["identity"],donor["caps"])
                            cache[key]=dict(start=s,command_m=cmd,ik=w["ik"],run=w["run"],outcome=r,status=r["status"] if w["run"] else w["status"])
                        status=cache[key]["status"]
                        states[label]=cache[key]["outcome"]["handoff"]
            decisions[label]=dict(status=status,command_m=cmd,execution=key,spacing=gaps)
        legs.append(dict(goal_m=goal,decisions=decisions,executions=cache))
    return dict(schema="daedalus.frame_dowel_sequence.v1",sources=dict((SCREEN,CONTROL,static.FIXTURE,replay.source.NOMINAL,static.MODEL)),
                models_sha256=screen["model"],design=donor["identity"],payload_kg=donor["payload_kg"],caps=donor["caps"],
                rates_hz=donor["rates_hz"],ticks=[16,16],initial_release=state,legs=legs,
                completed={k:s is not None for k,s in states.items()},nominal_status="ineligible_static_mass",
                scope="Reused position-only targets in fixed order; second policy query uses actual FK and achieved q/qd/reference. "
                "One selected simulated 125 g arm. Identical issued commands at identical starts share a run across methods. "
                "Nominal-arm dynamic outcomes, bore alignment, contact and hardware are unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
