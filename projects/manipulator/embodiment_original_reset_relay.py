"""Complete the paired reset-by-fixture control at the already registered relay goal."""
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_relay_cover_transfer as relay
from . import embodiment_reset_fixture_contrasts as contrasts
from core.assembly import forward_kinematics

io = relay.io
CONTROL = ("embodiment-reset-fixture-contrasts-v1.json",
           "1647b830b0567d08bc2efb1fac8b40c9f1c8189ae8d8ab33045c6d9b9b7ecde3")


def contrasts_for_run(control, result):
    score = result["assessment"]
    trace = result["run"]
    if result["start"] != dict(identity=control["identity"],release_sha256=control["original_indicator"]["release_sha256"]):
        raise ValueError("Different original release")
    if trace is not None:
        if trace["ticks"] != 64 or len(trace["trace"]) != 65 or io.digest(trace["trace"]) != score["trace_sha256"]:
            raise ValueError("Changed relay trace")
        witnesses = dict(requested_nm=trace["peak_requested_nm"], stress_pa=trace["stress_pa"],
                         tracking_m=trace["trace"][-1]["error_m"])
        if any(score["metrics"][k] != v for k, v in witnesses.items()):
            raise ValueError("Metrics disagree with relay run")
    elif score["metrics"] is not None or score["trace_sha256"] is not None:
        raise ValueError("Missing relay trace")
    original = contrasts.difference(control["original_indicator"]["metrics"], score["metrics"] or {})
    interaction = contrasts.difference(original, control["fixture_change_at_yaw_reset"])
    return dict(original_fixture_change=original, reset_by_fixture=interaction)


def audit():
    base, old, sockets, mid, excluded, reset = map(io.pinned,(CONTROL,contrasts.split.stations.RELAY,
                                               relay.SOCKET,relay.MID,relay.socket.CONTROL,relay.RESET))
    p = old["registration"]["body"]
    hist, train, query, roster, policy, donor, prep = relay.socket.previous.registry()
    append = cap.parent.gate.prior.rack.ferrule.append_history
    hist = append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extras = [dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extras.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extras.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist = append(hist, extras)
    if (io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]
            or any(p[k]!=policy[k] for k in ("model_sha256","caps","limits","rates_hz","payload_kg"))
            or base["goals_m"]["relay"]!=p["selected_goal_m"] or p["ticks"]!=base["ticks"] or p["ticks"]!=64):
        raise ValueError("Different relay protocol")
    starts=[]
    for wall, d in roster:
        bc, geo = relay.sim.source.radial.bc, relay.sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,wall))
        state=cap.verify_release(d)
        control=base["rows"][f"{wall:.2f}"]
        if (geo.properties(arm)["design_sha256"]!=d["identity"]["arm_sha256"] or d["identity"]!=control["identity"]
                or io.digest(state)!=control["original_indicator"]["release_sha256"] or not arm.within_limits(state["q_rad"],tol=0)):
            raise ValueError("Unmatched commissioning or plant")
        starts.append((arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,d["identity"]))
    screening=relay.register(starts,hist,train,p)["body"]
    fixed,=[c for c in screening["candidates"] if c["goal_m"]==p["selected_goal_m"]]
    results={}
    for (wall,_),start,check in zip(roster,starts,fixed["checks"],strict=True):
        permitted=fixed["spacing"]["eligible"] and check["eligible"]
        candidate=dict(fixed,checks=[check],eligible=permitted)
        body=dict(p,starts=[dict(identity=start[3],release_sha256=io.digest(start[2]))],
                  candidates=[candidate],selected_goal_m=fixed["goal_m"] if permitted else None,
                  order="One fixed archived target; no replacement.")
        registration=dict(body=body,sha256=io.digest(body))
        row,=relay.socket.execute(registration,[start],query,donor,prep)
        wall_key=f"{wall:.2f}"
        results[wall_key]=dict(registration=registration,result=row,**contrasts_for_run(base["rows"][wall_key],row))
    return dict(schema="daedalus.original_reset_relay.v1",sources=dict((CONTROL,contrasts.split.stations.RELAY,relay.RESET,
                relay.SOCKET,relay.MID,relay.socket.CONTROL,cap.NOMINAL,cap.previous.CONTROL)),
                goal_m=p["selected_goal_m"],rows=results,
                scope="Two original-reset simulated relay controls. Interaction is the yaw-reset fixture change minus "
                      "the original-reset fixture change. One deterministic execution per cell; no uncertainty estimate or batch duty.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
