"""Two-level inspection rack with a sealed minimum distance from prior task goals."""
import math

from core.assembly import forward_kinematics
import numpy as np

from . import embodiment_ferrule_nest_transfer as ferrule
from . import embodiment_dowel_gauge_retarget as static

io, source, sim, dev = ferrule.io, ferrule.source, ferrule.sim, ferrule.dev
FERRULE = ("embodiment-ferrule-nest-transfer-v1.json",
           "d7b4ead005689a9e22fe88c96511e16c6fe3b183a041807005ad26fc7507b147")
TASK = dict(family="two_level_inspection_rack", frame="robot_base", origin_mm=[410,230,85],
            pitch_z_mm=25, min_historical_goal_m=.020, deadlines_s=[.5,1.])


def separation(goals, bank, train):
    rows = []
    for g in goals:
        old = min(bank[0], key=lambda point: math.dist(g,point))
        gap = math.dist(g,old)
        train_gap = min(math.dist(g,r["goal_m"]) for r in train)
        rows.append(dict(goal_m=g,nearest_historical_m=old,historical_gap_m=gap,train_gap_m=train_gap,
                         eligible=gap >= TASK["min_historical_goal_m"] and train_gap >= dev.replay.policy.SPACING))
    return rows


def audit():
    choice = io.pinned(ferrule.previous.transfer.CHOICE)
    old_protocol = ferrule.seal(choice)["body"]
    origin = TASK["origin_mm"]
    goals = [[origin[0]/1000,origin[1]/1000,(origin[2]+n*TASK["pitch_z_mm"])/1000] for n in range(2)]
    protocol = dict(old_protocol, fixture=TASK, goals_m=goals)
    seal = io.digest(protocol)
    old = io.pinned(ferrule.previous.FIRST)
    seq = io.pinned(ferrule.SEQUENCE)
    last = io.pinned(FERRULE)
    donors = dict(zip(("40x80x3.56","50x70x3.5"),map(io.pinned,(source.NOMINAL,dev.ASPECT)),strict=True))
    model = io.pinned(dev.replay.ADAPTER)["model"]
    axial = io.pinned(source.base.ADAPTER)["model"]
    dowel = io.pinned(dev.replay.policy.DOWEL)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(source.base.adapter.EVALUATION))
    records = [dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in donors["40x80x3.56"]["legs"] +
               [r["outcome"] for r in dowel["trials"]]]
    for case in old["cases"].values():
        records.extend(dict(goal_m=g,tool_m=case["achieved_tool_m"]) for g in choice["goals_m"])
    bank = ferrule.append_history(bank,records)
    rows = [r for c in old["cases"].values() for r in c["trials"]]
    rows.extend(c["second"] for c in seq["cases"].values())
    rows.extend(donors["50x70x3.5"]["legs"])
    bank = ferrule.append_history(bank,[dict(goal_m=r["goal_m"],tool_m=r["tool_m"]) for r in rows if r.get("tool_m")])
    if (io.digest(bank) != last["historical_bank_sha256"] or io.digest(old_protocol) != last["protocol"]["sha256"]
            or io.digest(model["body"]) != protocol["model_sha256"] or model["sha256"] != protocol["model_sha256"]
            or model["body"]["parent_sha256"] != axial["sha256"] or io.digest(trained["model"]) != axial["body"]["parent_sha256"]):
        raise ValueError("Incompatible history or frozen policy")
    rows = [dict(goal_m=r["goal_m"],tool_m=r.get("tool_m")) for c in last["cases"].values() for r in c["legs"]]
    bank = ferrule.append_history(bank,rows)
    train = trained["train_rows"] + axial["body"]["synthetic_equivalents"] + model["body"]["added"]
    spacing = separation(goals,bank,train)
    accepted = all(r["eligible"] for r in spacing)
    cases = {}
    for name,donor in donors.items():
        state = donor["release"]
        identity = donor["identity"]
        if (io.digest(state) != protocol["releases"][name] or identity != choice["cases"][name]["identity"]
            or donor["caps"] != protocol["caps"] or donor["limits"] != protocol["limits"] or donor["rates_hz"] != [32,256]
            or donor["rates_hz"] != protocol["rates_hz"] or protocol["ticks"] != 16
            or donor["payload_kg"] != protocol["payload_kg"] or donor["payload_kg"] != source.parent.commissioning.loaded.MASS):
            raise ValueError("Changed design release or physical gates")
        bc, geo = sim.source.radial.bc, sim.source.transfer.wall
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
        props = geo.properties(arm)
        if props != donor["properties"]:
            raise ValueError("Different geometry")
        measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs = []
        for goal in goals:
            # Independent geometric diagnostic. It cannot issue or replace a policy command.
            ik = bc.solve_position(arm,goal,donor["release"]["q_rad"],.0001,[4.]*6,70,2700.) if accepted else None
            endpoint = None
            if ik and ik["position_status"] == "reached" and ik["within_joint_limits"]:
                endpoint = static.endpoint(arm,props,measure,ik["retarget_q_rad"],goal,identity["mass_kg"],donor)
            leg = dict(goal_m=goal,start=state,decision=None,run=None,result=None,
                       status="blocked_predecessor" if accepted else "excluded_fixture")
            if accepted and state is not None:
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                delta = np.subtract(goal,tool)
                gap = min(math.dist(delta,r["delta_m"]) for r in train)
                leg.update(tool_m=tool,delta_gap_m=gap)
                if gap < dev.replay.policy.SPACING:
                    leg["status"] = "excluded_training"
                else:
                    parent = source.parent.attempt(arm,measure,state,goal,axial,docs,trained,bank,identity,protocol)
                    leg.update(parent)
                    if parent["decision"] and parent["decision"]["status"] == "abstained":
                        action = dev.replay.policy.extend(model,parent["decision"],tool,goal)
                        executed = sim.rail.edge.execute(arm,state,goal,action,measure,identity["inertia_kg_m2"],protocol["limits"])
                        result = source.base.disposition(executed["run"],state,identity,protocol["caps"])
                        leg.update(executed,result=result,status=result["status"] if executed["run"] else executed["status"])
            state = leg["result"]["handoff"] if leg["result"] else None
            legs.append(dict(policy=leg,independent_position_ik=ik,static_endpoint=endpoint))
        cases[name] = dict(identity=identity,legs=legs,route_passed=state is not None if accepted else None)
    return dict(schema="daedalus.inspection_rack_transfer.v1",protocol=protocol,protocol_sha256=seal,
                sources=dict([FERRULE,ferrule.SEQUENCE,ferrule.previous.FIRST,ferrule.previous.transfer.CHOICE,
                              source.NOMINAL,dev.ASPECT,dev.replay.ADAPTER]),
                bank_sha256=io.digest(bank),bank_goal_count=len(bank[0]),spacing=spacing,fixture_eligible=accepted,
                cases=cases,selected_passed=cases[protocol["choice"]]["route_passed"],
                scope="Authored two-level rack; separation scoped to pinned task bank. Independent static IK never drives the plant.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
