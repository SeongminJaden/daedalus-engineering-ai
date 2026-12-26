"""Choose one geometry-separated terminal-block inspection station before inference."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_guide_rail_wall_sequence as sequence
from . import embodiment_offset_bore_lessons as lessons

parent,io,source,sim = sequence.parent,sequence.io,sequence.source,sequence.sim
SEQUENCE = ("embodiment-guide-rail-wall-sequence-v1.json","fce1282d44d5f55f52598b8b041cacb5bde5f040f1773ede14605dcb0ca81a9b")
LESSONS = ("embodiment-offset-bore-lessons-v1.json","d5edd1d73b39e4d3e1e5c99d6f373a984d23fcd831ce868dd2439ace26fbba43")
TASK = dict(family="terminal_block_indicator_station",frame="robot_base",plane_x_mm=464,rail_z_mm=85,
            stations_y_mm=[240,265,290],rule="first geometrically eligible ascending y; query that station only",ticks=32)


def select(bank,training,tools):
    roster = []
    for y in TASK["stations_y_mm"]:
        goal = [TASK["plane_x_mm"]/1000,y/1000,TASK["rail_z_mm"]/1000]
        spacing, = parent.gate.prior.rack.separation([goal],bank,training)
        starts = []
        for tool in tools:
            delta = np.subtract(goal,tool)
            gap = min(math.dist(delta,r["delta_m"]) for r in training)
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
                overlap = False
            except ValueError:
                overlap = True
            starts.append(dict(tool_m=tool,delta_training_gap_m=gap,history_overlap=overlap))
        eligible = len(starts)==2 and spacing["eligible"] and all(
            not s["history_overlap"] and s["delta_training_gap_m"] >= parent.replay.guide.dev.replay.policy.SPACING for s in starts)
        roster.append(dict(goal_m=goal,spacing=spacing,requests=starts,eligible=eligible))
    return roster,next((r["goal_m"] for r in roster if r["eligible"]),None)


def audit():
    gate=parent.gate
    refs = (SEQUENCE,LESSONS,lessons.EVALUATION,lessons.prior.EXCLUDED,lessons.prior.parent.CALIBRATION,
            lessons.prior.parent.aspect.PRIOR,parent.replay.guide.CONTROL,gate.DRAWER,gate.prior.CABLE,
            source.NOMINAL,source.parent.PREP,source.base.ADAPTER,parent.replay.guide.dev.replay.ADAPTER)
    seq,lesson,bore,excluded,cal,clip,rail,drawer,cable,donor,prep,axial,diag = map(io.pinned,refs)
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = gate.prior.history(donor,trained,matched,face,docs,cable)
    append = gate.prior.rack.ferrule.append_history
    if io.digest(bank)!=drawer["history_sha256"] or seq["policy_sha256"] != cable["model"]["sha256"]:
        raise ValueError("Changed historical tasks or Cartesian policy")
    bank = append(bank,[dict(goal_m=r["goal_m"],tool_m=cable["tool_m"]) for d in (drawer,clip) for r in d["trials"]])
    train = (trained["train_rows"]+axial["model"]["body"]["synthetic_equivalents"]+diag["model"]["body"]["added"]
             +cable["training_rows"]+cal["training"]+clip["training"]+lesson["training"])
    former_tools = [r["tool_m"] for r in excluded["rows"]]
    bank = append(bank,[dict(goal_m=g,tool_m=t) for t in former_tools for g in seq["goals_m"]])
    if io.digest(bank)!=excluded["history_sha256"]:
        raise ValueError("Unmatched prior spatial registry")
    bank = append(bank,[dict(goal_m=g,tool_m=t) for t in former_tools for g in excluded["protocol"]["goals_m"]])
    if io.digest(bank)!=bore["protocol"]["history_sha256"]:
        raise ValueError("Unmatched bore registry")
    bank = append(bank,[dict(goal_m=g,tool_m=t) for t in former_tools for row in bore["roster"] for g in row["goals_m"]])
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arms,states,tools = [],[],[]
    for b in seq["branches"]:
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(b["section_mm"]))
        if geo.properties(arm)["design_sha256"]!=b["identity"]["arm_sha256"]:
            raise ValueError("Unmatched plant")
        second=b["second"]
        state=sequence.handoff(second["run"],second["assessment"]) if b["route_passed"] else None
        if state:
            tools.append(forward_kinematics(arm,state["q_rad"]).tool_position().tolist())
            first_start = io.pinned(sequence.RELEASE)["release"] if b["section_mm"]!=donor["section_mm"] else donor["release"]
            bank=append(bank,[dict(goal_m=seq["goals_m"][0],tool_m=forward_kinematics(arm,first_start["q_rad"]).tool_position().tolist()),
                              dict(goal_m=seq["goals_m"][1],tool_m=second["tool_m"])])
        arms.append(arm)
        states.append(state)
    roster,goal = select(bank,train,tools)
    protocol=dict(task=TASK,roster=roster,goal_m=goal,history_sha256=io.digest(bank),training_sha256=io.digest(train),
                  handoffs=[io.digest(s) if s else None for s in states],policy_sha256=seq["policy_sha256"],
                  identities=[b["identity"] for b in seq["branches"]],sources=dict(refs),rates_hz=seq["rates_hz"],
                  payload_kg=seq["payload_kg"],caps=seq["caps"],limits=seq["limits"])
    seal=io.digest(protocol)
    results=[]
    for b,arm,state in zip(seq["branches"],arms,states,strict=True):
        leg=None
        if goal is not None and state is not None:
            measure=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            leg=parent.mark(arm,measure,state,dict(goal_m=goal,policy_sha256=seq["policy_sha256"]),donor,prep,rail,b["identity"])
        results.append(dict(section_mm=b["section_mm"],handoff=state,leg=leg,
                            status=leg["assessment"]["request_status"] if leg else "no_paired_eligible_station"))
    return dict(schema="daedalus.terminal_block_station.v1",protocol=protocol,protocol_sha256=seal,results=results,
                scope="New authored Cartesian fixture from reused achieved route endpoints. Shared prior history, synthetic dynamics; "
                      "geometry-only station choice, fixed policy and controller. No sensing simulated.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
