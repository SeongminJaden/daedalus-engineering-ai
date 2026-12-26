"""Sequential 16+16 tick replay using the archived first-pad achieved state."""
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_terminal_strip_transfer as transfer

io, sim, source, dev = transfer.io, transfer.sim, transfer.source, transfer.dev
FIRST = ("embodiment-terminal-strip-transfer-v1.json",
         "5883c0cdc36dce532219839f598ef0bb7e76487ffae62a8457b15bf4bc0de786")


def handoff(case, protocol):
    first = case["trials"][0]
    if first["goal_m"] != protocol["goals_m"][0]:
        raise ValueError("Different first mark")
    if first["run"] is None:
        if first["status"] == "passed":
            raise ValueError("Missing passed first-mark trace")
        return None
    verdict = source.base.disposition(first["run"], case["start"], case["identity"], protocol["caps"])
    if first["result"] != verdict or first["status"] != verdict["status"]:
        raise ValueError("Unverified first-mark gates or handoff")
    return verdict["handoff"]


def audit():
    parent = io.pinned(FIRST)
    development = io.pinned(transfer.CHOICE)
    if io.digest(transfer.freeze(development)) != io.digest(parent["protocol"]):
        raise ValueError("Changed development choice or independent-pad controls")
    p = parent["protocol"]["body"]
    goal = p["goals_m"][1]
    adapter = io.pinned(dev.replay.ADAPTER)
    axial = io.pinned(source.base.ADAPTER)["model"]
    nominal, aspect = map(io.pinned,(source.NOMINAL,dev.ASPECT))
    dowel = io.pinned(dev.replay.policy.DOWEL)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(source.base.adapter.EVALUATION))
    history = [dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in nominal["legs"]+[r["outcome"] for r in dowel["trials"]]]
    for c in parent["cases"].values():
        history.extend(dict(goal_m=g,tool_m=c["achieved_tool_m"]) for g in development["goals_m"])
    extra = sim.axis.edge.exclusions(history)
    bank = [sorted(set(a).union(b)) for a,b in zip(bank,extra,strict=True)]
    if (io.digest(bank) != parent["historical_bank_sha256"] or io.digest(adapter["model"]["body"]) != p["model_sha256"]
            or adapter["model"]["sha256"] != p["model_sha256"] or adapter["model"]["body"]["parent_sha256"] != axial["sha256"]
            or io.digest(trained["model"]) != axial["body"]["parent_sha256"] or p["ticks"] != 16
            or p["clock_hz"] != [32,256] or p["payload_kg"] != source.parent.commissioning.loaded.MASS):
        raise ValueError("Mismatched support bank, model or motion protocol")
    samples = trained["train_rows"] + axial["body"]["synthetic_equivalents"] + adapter["model"]["body"]["added"]
    cases = {}
    for name, donor in (("40x80x3.56", nominal), ("50x70x3.5", aspect)):
        case = parent["cases"][name]
        first, independent = case["trials"]
        if case["identity"] != donor["identity"] or case["start"] != donor["release"] or independent["goal_m"] != goal:
            raise ValueError("Different reference geometry, release or second mark")
        state = handoff(case,p)
        second = dict(status="blocked_by_first", start=state, goal_m=goal, decision=None, run=None, result=None)
        if state is not None:
            bc, geo = sim.source.radial.bc, sim.source.transfer.wall
            arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
            if geo.properties(arm) != donor["properties"]:
                raise ValueError("Different second-leg plant")
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            delta = np.subtract(goal,tool)
            gaps = {k:min(math.dist(v,r[k]) for r in samples) for k,v in (("goal_m",goal),("delta_m",delta))}
            second.update(tool_m=tool,spacing_m=gaps)
            if min(gaps.values()) < dev.replay.policy.SPACING:
                second.update(status="excluded_training")
            else:
                stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                leg = source.parent.attempt(arm,stock,state,goal,axial,docs,trained,bank,case["identity"],p)
                second.update(leg)
                old = leg["decision"]
                if old is not None and old["status"] == "abstained":
                    action = dev.replay.policy.extend(adapter["model"],old,tool,goal)
                    execution = sim.rail.edge.execute(arm,state,goal,action,stock,case["identity"]["inertia_kg_m2"],p["limits"])
                    verdict = source.base.disposition(execution["run"],state,case["identity"],p["caps"])
                    second.update(execution,result=verdict,status=verdict["status"] if execution["run"] else execution["status"])
        cases[name] = dict(identity=case["identity"],release_sha256=p["releases"][name],
                           first_status=first["status"],first_trace_sha256=first["run"]["trace_sha256"] if first["run"] else None,
                           independent_second_status=independent["status"],
                           independent_second_trace_sha256=independent["run"]["trace_sha256"] if independent["run"] else None,
                           second=second,route_passed=second["status"] == "passed")
    return dict(schema="daedalus.terminal_strip_sequence.v1",sources=dict([FIRST,transfer.CHOICE,dev.replay.ADAPTER,
                source.NOMINAL,dev.ASPECT]),protocol=parent["protocol"],sequential_deadlines_s=[.5,1.],
                historical_bank_sha256=io.digest(bank),cases=cases,selected_passed=cases[p["choice"]]["route_passed"],
                scope="Reused fixture, frozen section selection. Consecutive simulated marks; actual q, qd and reference carried.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
