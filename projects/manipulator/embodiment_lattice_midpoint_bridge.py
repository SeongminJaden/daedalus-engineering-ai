"""Test a single geometric midpoint after the achieved lattice mark on both arms."""
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_lattice_to_high as reverse

io, strata, relay = reverse.io, reverse.strata, reverse.relay
REVERSE = ("embodiment-lattice-to-high-v1.json", "a37f32395d51e6053b85d5000ea7fecdc8236f576d6172d174b1cc6b9761fb06")


def midpoint_mm(goals):
    start, end = goals
    return [(1000*a + 1000*b)/2 for a,b in zip(start,end,strict=True)]


def verified_start(row, source, registration, start):
    arm, _, initial, identity = start
    if source["start"] != row["start"] or row["start"] != dict(identity=identity,release_sha256=io.digest(initial)):
        raise ValueError("Different commissioning release")
    evidence, state = reverse.shared_release(source,registration,initial)
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    if (state != row["state"] or tool != row["tool_m"]
            or any(evidence[k] != b["first"] for k,b in row["branches"].items())):
        raise ValueError("Different achieved lattice handoff")
    return (arm,tool,state,identity),evidence["frozen"]["trace"]


def audit():
    lattice, prior, levels, adapter = map(io.pinned,(strata.CONTROL,REVERSE,reverse.forward.choice.STRATA,strata.lattice.ADAPTER))
    starts,hist,train,_ = strata.lattice.geometry_inputs()
    _,_,query,_,policy,donor,prep = relay.socket.previous.registry()
    goals = prior["protocol"]["goals_m"]
    mm = midpoint_mm(goals)
    reg = lattice["registration"]
    if (reg["body"]["selected_goal_m"] != goals[0] or levels["cases"]["95"]["registration"]["body"]["selected_goal_m"] != goals[1]
            or prior["protocol"]["models"] != [policy["model_sha256"],adapter["model"]["sha256"]]
            or io.digest(adapter["model"]["body"]) != adapter["model"]["sha256"]):
        raise ValueError("Changed checkpoint or route")
    handoffs = [verified_start(r,s,reg,i) for r,s,i in zip(prior["rows"],lattice["rows"],starts,strict=True)]
    history = [dict(goal_m=g,tool_m=t) for g in [goals[0],*(c["registration"]["body"]["selected_goal_m"]
               for c in levels["cases"].values())] for _,t,_,_ in starts]
    history.extend(dict(goal_m=goals[1],tool_m=r["tool_m"]) for r in prior["rows"])
    control = io.pinned(reverse.FORWARD)
    history.extend(dict(goal_m=goals[0],tool_m=b["tool_m"]) for r in control["rows"]
                   for b in r["branches"].values() if "tool_m" in b)
    hist = relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,history)
    plan = dict(strata.lattice.PLAN,origin_mm=mm,counts=[1,1,1])
    screen, = strata.lattice.evaluate(plan,[s for s,_ in handoffs],hist,train)["cells"]
    goal = [x/1000 for x in mm]
    rack = relay.cap.parent.gate.prior.rack
    spacing, = rack.separation([goal],hist,train)
    protocol = dict(nearest_historical_goal_m=spacing["nearest_historical_m"],
                    minimum_historical_gap_m=rack.TASK["min_historical_goal_m"],sources=dict((REVERSE,strata.CONTROL,reverse.FORWARD,reverse.forward.choice.STRATA,strata.lattice.ADAPTER)),
                    goals_m=goals,midpoint_m=goal,ticks=64,history_sha256=io.digest(hist),training_sha256=io.digest(train),
                    models=prior["protocol"]["models"],predecessor_traces=[t for _,t in handoffs],
                    screen=screen,rule="One arithmetic midpoint of the two registered goals. Require paired geometric admission.")
    seal = io.digest(protocol)
    rows = []
    for start,trace in handoffs:
        _,tool,state,ident = start
        receipt = dict(identity=ident,release_sha256=io.digest(state))
        body = dict(reg["body"],starts=[receipt],selected_goal_m=goal,candidates=[dict(goal_m=goal,eligible=screen["eligible"])],
                    predecessor_trace_sha256=trace,midpoint_protocol_sha256=seal,history_sha256=io.digest(hist))
        branch = dict(body=body,sha256=io.digest(body))
        result = strata.previous.execute(start,branch,query,adapter["model"],donor,prep) if screen["eligible"] else None
        rows.append(dict(start=receipt,tool_m=tool,predecessor_trace_sha256=trace,registration=branch,midpoint=result,
                         status="evaluated" if result else "geometry_excluded",final_goal_physical_passed=None))
    return dict(schema="daedalus.lattice_midpoint_bridge.v1",protocol=protocol,protocol_sha256=seal,rows=rows,
                unique_plant_runs=sum(w["run"] is not None for r in rows if r["midpoint"] for w in r["midpoint"]["executions"].values()),
                scope="Exploratory midpoint on reused synthetic route. 64 ticks from achieved lattice state; final goal unexecuted. "
                      "Joint history, policy support and physical gates are distinct; no training or replacements.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
