"""Frozen two-section comparison on two ordered datums of a new synthetic ferrule nest."""
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_terminal_strip_sequence as previous

io, sim, source, dev = previous.io, previous.sim, previous.source, previous.dev
SEQUENCE = ("embodiment-terminal-strip-sequence-v1.json",
            "db52d4babdabc1c32985a9fe63253151c78c43728c943b0b3eafd9a5f548ac6b")
FIXTURE = dict(family="stepped_ferrule_inspection_nest", frame="robot_base",
               origin_mm=[450,188,39], second_offset_mm=[6,-8,6], deadlines_s=[.5,1.])


def seal(choice):
    selected = dev.choose(choice["cases"], choice["goals_m"])
    if selected != choice["selected"] or selected is None:
        raise ValueError("Unverified design choice")
    origin = FIXTURE["origin_mm"]
    goals = [[x/1000 for x in origin], [(x+d)/1000 for x,d in zip(origin,FIXTURE["second_offset_mm"],strict=True)]]
    body = dict(fixture=FIXTURE,goals_m=goals,choice=selected,selection_source=previous.transfer.CHOICE,
                releases={k:c["release_sha256"] for k,c in choice["cases"].items()},caps=choice["caps"],
                limits=choice["limits"],ticks=choice["ticks"],rates_hz=choice["clock_hz"],payload_kg=choice["payload_kg"],
                model_sha256=choice["model_sha256"])
    return dict(body=body,sha256=io.digest(body))


def append_history(bank,rows):
    extra = sim.axis.edge.exclusions(rows)
    return [sorted(set(a).union(b)) for a,b in zip(bank,extra,strict=True)]


def audit():
    choice = io.pinned(previous.transfer.CHOICE)
    protocol = seal(choice)
    p = protocol["body"]
    old = io.pinned(previous.FIRST)
    sequential = io.pinned(SEQUENCE)
    donors = dict(zip(("40x80x3.56","50x70x3.5"),map(io.pinned,(source.NOMINAL,dev.ASPECT)),strict=True))
    adapter = io.pinned(dev.replay.ADAPTER)["model"]
    axial = io.pinned(source.base.ADAPTER)["model"]
    dowel = io.pinned(dev.replay.policy.DOWEL)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(source.base.adapter.EVALUATION))
    history = [dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in donors["40x80x3.56"]["legs"]+
               [r["outcome"] for r in dowel["trials"]]]
    for case in old["cases"].values():
        history.extend(dict(goal_m=g,tool_m=case["achieved_tool_m"]) for g in choice["goals_m"])
    bank = append_history(bank,history)
    if (io.digest(bank) != old["historical_bank_sha256"] or io.digest(bank) != sequential["historical_bank_sha256"]
            or sequential["protocol"] != old["protocol"] or io.digest(adapter["body"]) != adapter["sha256"]
            or adapter["sha256"] != p["model_sha256"] or adapter["body"]["parent_sha256"] != axial["sha256"]
            or io.digest(trained["model"]) != axial["body"]["parent_sha256"]):
        raise ValueError("Different historical bank, model or training lineage")
    observed = [leg for c in old["cases"].values() for leg in c["trials"]]
    observed.extend(c["second"] for c in sequential["cases"].values())
    observed.extend(donors["50x70x3.5"]["legs"])
    bank = append_history(bank,[dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in observed if l.get("tool_m")])
    samples = trained["train_rows"] + axial["body"]["synthetic_equivalents"] + adapter["body"]["added"]
    cases = {}
    for name,donor in donors.items():
        state = donor["release"]
        ident = donor["identity"]
        if (ident != choice["cases"][name]["identity"] or io.digest(state) != p["releases"][name]
                or donor["payload_kg"] != p["payload_kg"] or p["payload_kg"] != source.parent.commissioning.loaded.MASS
                or p["ticks"] != 16 or p["rates_hz"] != [32,256] or p["caps"] != donor["caps"]
                or p["limits"] != donor["limits"]):
            raise ValueError("Changed release, design or physical protocol")
        geo,bc = sim.source.transfer.wall,sim.source.radial.bc
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
        if geo.properties(arm) != donor["properties"]:
            raise ValueError("Different as-built section")
        measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs = []
        for goal in p["goals_m"]:
            leg = dict(start=state,goal_m=goal,decision=None,ik=None,run=None,result=None,status="blocked_predecessor")
            if state is not None:
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                delta = np.subtract(goal,tool)
                spacing = {k:min(math.dist(r[k],v) for r in samples) for k,v in (("goal_m",goal),("delta_m",delta))}
                leg.update(tool_m=tool,spacing_m=spacing)
                if min(spacing.values()) < dev.replay.policy.SPACING:
                    leg["status"] = "excluded_training"
                else:
                    parent = source.parent.attempt(arm,measure,state,goal,axial,docs,trained,bank,ident,p)
                    leg.update(parent)
                    if parent["decision"] and parent["decision"]["status"] == "abstained":
                        action = dev.replay.policy.extend(adapter,parent["decision"],tool,goal)
                        execution = sim.rail.edge.execute(arm,state,goal,action,measure,ident["inertia_kg_m2"],p["limits"])
                        verdict = source.base.disposition(execution["run"],state,ident,p["caps"])
                        leg.update(execution,result=verdict,status=verdict["status"] if execution["run"] else execution["status"])
                state = leg["result"]["handoff"] if leg["result"] else None
            legs.append(leg)
        cases[name] = dict(identity=ident,release_sha256=io.digest(donor["release"]),legs=legs,route_passed=state is not None)
    return dict(schema="daedalus.ferrule_nest_transfer.v1",protocol=protocol,
                sources=dict([SEQUENCE,previous.FIRST,previous.transfer.CHOICE,source.NOMINAL,dev.ASPECT,dev.replay.ADAPTER]),
                historical_bank_sha256=io.digest(bank),historical_goal_gap_m=[min(math.dist(g,h) for h in bank[0]) for g in p["goals_m"]],
                cases=cases,selected_passed=cases[p["choice"]]["route_passed"],
                scope="New authored Cartesian fixture, known commissioning protocol. Fixed choice and sequential dynamics; no sensing or contact.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
