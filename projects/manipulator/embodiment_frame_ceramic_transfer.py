"""Frozen frame-conditioned short arm on one predeclared synthetic ceramic-nest witness."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_dowel_sequence as prior
from . import embodiment_locator_fork_transfer as history

SEQUENCE=("embodiment-frame-dowel-sequence-v1.json","950ed332c497e7a669b1514f40be253a2622bed2035a08eb9d5655da39501923")
LOCATOR=("embodiment-locator-fork-transfer-v1.json","453882a33e2dbe03d66f126e08242fbe5bad7821f2ae4027fd59d4f95da0823b")
DATUM_MM=(426,159,41)
STANDOFF_MM=(12,0,0)
GOAL=[(a+b)/1000 for a,b in zip(DATUM_MM,STANDOFF_MM,strict=True)]
io,sim=prior.io,prior.sim


def admission(goal,tool,bank,train):
    delta=np.subtract(goal,tool)
    g=min(math.dist(goal,r["goal_m"]) for r in train)
    v=min(math.dist(delta,r["delta_m"]) for r in train)
    try:
        sim.axis.edge.reject_overlap(goal,tool,bank)
        separate=True
    except ValueError:
        separate=False
    return dict(training_goal_gap_m=g,training_delta_gap_m=v,historical_goal_gap_m=min(math.dist(goal,p) for p in bank[0]),
                admitted=separate and min(g,v)>=sim.cube.SPACING_M,history_separate=separate)


def audit():
    seq,screen,fixture,donor,ck,locator=map(io.pinned,(SEQUENCE,prior.SCREEN,prior.static.FIXTURE,prior.replay.source.NOMINAL,prior.static.MODEL,LOCATOR))
    state=prior.replay.check_release(fixture,donor)
    if (seq["sources"].get(prior.SCREEN[0])!=prior.SCREEN[1] or seq["initial_release"]!=state
            or screen["minimum_mass_static"]!={"hull":"short","radial":"short"} or ck["model"]["sha256"]!=seq["models_sha256"]
            or seq["caps"]!=donor["caps"] or seq["design"]!=donor["identity"] or seq["rates_hz"]!=[32,256]
            or seq["payload_kg"]!=prior.replay.source.parent.commissioning.loaded.MASS):
        raise ValueError("Different commissioning, design or model")
    arm=sim.source.transfer.wall.section_arm(sim.source.radial.bc._changed_forearm_length(sim.source.radial.bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if sim.source.transfer.wall.properties(arm)!=donor["properties"]:
        raise ValueError("Different physical plant")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    hist,train,_,refs=history.history()
    if io.digest(hist)!=locator["registration"]["history_sha256"]:
        raise ValueError("Changed prior registration bank")
    extras=[dict(goal_m=leg["goal_m"],tool_m=forward_kinematics(arm,w["start"]["q_rad"]).tool_position().tolist())
            for leg in seq["legs"] for w in leg["executions"].values()]
    # Include the unexecuted locator goal as a prior authored point.
    hist=history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,extras)
    hist=[sorted(set(hist[0])|{tuple(locator["registration"]["goal_m"])}),hist[1]]
    lessons,_=prior.static.adapter.load(prior.static.adapter.fmt.ROOT,prior.static.adapter.TRAIN,"source_teacher_sha256")
    gate=admission(GOAL,tool,hist,train+lessons)
    fs=screen["frame"]
    reg=dict(family="synthetic ceramic nest side witness",datum_mm=DATUM_MM,standoff_mm=STANDOFF_MM,goal_m=GOAL,
             selected_design=donor["identity"],frame=fs,checkpoint=ck["model"]["sha256"],start_sha256=io.digest(state),
             ticks=16,rates_hz=seq["rates_hz"],caps=seq["caps"],limits=donor["limits"],payload_kg=seq["payload_kg"],
             history_sha256=io.digest(hist),training_sha256=io.digest(train+lessons),geometry_sources=refs,
             exclusion_rule="Registered dowel exact historical goal/request checks and minimum 4 mm training goal and displacement gaps.",
             admission=gate)
    seal=io.digest(reg)
    decisions={}
    runs={}
    if gate["admitted"]:
        rot,off=prior.static.adapter.frame(fs)
        commands=prior.static.adapter.predict(ck["model"],1000*(rot.T@(np.array(tool)-off)),1000*(rot.T@(np.array(GOAL)-off)),fs)
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for label,cmd in commands.items():
            key=None
            status="abstained"
            if cmd is not None:
                key=io.digest([seal,cmd])
                if key not in runs:
                    w=sim.rail.edge.execute(arm,state,GOAL,dict(command_m=cmd),stock,donor["identity"]["inertia_kg_m2"],donor["limits"])
                    disposition=prior.replay.source.base.disposition(w["run"],state,donor["identity"],donor["caps"])
                    runs[key]=dict(command_m=cmd,run=w["run"],ik=w["ik"],assessment=disposition,
                                   status=disposition["status"] if w["run"] else w["status"])
                status=runs[key]["status"]
            decisions[label]=dict(status=status,execution=key)
    else:
        decisions={k:dict(status="geometry_excluded",execution=None) for k in ("hull","radial")}
    return dict(schema="daedalus.frame_ceramic_transfer.v1",sources=dict((SEQUENCE,prior.SCREEN,prior.static.FIXTURE,prior.replay.source.NOMINAL,prior.static.MODEL,LOCATOR)),
                registration=reg,registration_sha256=seal,decisions=decisions,witnesses=runs,
                scope="One authored point with fixed selected arm, declared synthetic frame and shared commissioning release. "
                "Disjoint from verified training and prior bank under stated gates; not fresh commissioning, sensing, contact or hardware.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
