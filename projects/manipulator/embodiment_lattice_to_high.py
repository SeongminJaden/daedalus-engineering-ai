"""One reversed, continuous two-datum route, using archived lattice terminal states."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_high_to_lattice as forward

io, strata, relay = forward.io, forward.strata, forward.relay
FORWARD = ("embodiment-high-to-lattice-v1.json", "b9a9f82652072fc89fbdaef14093f60480c60e169233eda3451c25eca5b210bc")


def shared_release(row, registration, initial):
    """Reuse a common predecessor only while both policies authorize the exact same state."""
    fields = {"frozen": "model_sha256", "combined": "combined_model_sha256"}
    entries = {label: forward.handoff(row, label, registration["body"][field], registration, initial)
               for label, field in fields.items()}
    first, second = entries.values()
    if (first[1] is None or second[1] is None or first[0]["trace"] != second[0]["trace"]
            or first[1] != second[1]):
        raise ValueError("Reversed paired trial requires a common authorized first trace")
    return {label: outcome for label, (outcome, _) in entries.items()}, first[1]


def audit():
    original, high, control, adapter = map(io.pinned, (strata.CONTROL, forward.choice.STRATA, FORWARD, strata.lattice.ADAPTER))
    starts, hist, train, _ = strata.lattice.geometry_inputs()
    _, _, query, _, policy, donor, prep = relay.socket.previous.registry()
    reg = original["registration"]
    p = reg["body"]
    h = high["cases"]["95"]["registration"]
    goal = h["body"]["selected_goal_m"]
    hist = relay.cap.parent.gate.prior.rack.ferrule.append_history(
        hist, [dict(goal_m=p["selected_goal_m"], tool_m=tool) for _, tool, _, _ in starts])
    model = adapter["model"]
    if (any(io.digest(r["body"]) != r["sha256"] for r in (reg, h, high["registration"], model))
            or h["body"]["paired_registration_sha256"] != high["registration"]["sha256"]
            or any(h["body"][k] != p[k] for k in ("starts","rates_hz","ticks","caps","limits","payload_kg","model_sha256","combined_model_sha256"))
            or io.digest(hist) != high["registration"]["body"]["history_sha256"]
            or io.digest(train) != p["training_exclusion_sha256"]
            or policy["model_sha256"] != p["model_sha256"] or model["sha256"] != p["combined_model_sha256"]
            or [goal, p["selected_goal_m"]] != control["protocol"]["goals_m"]):
        raise ValueError("Reversed route or model differs from matched control")
    protocol = dict(sources=dict((strata.CONTROL, forward.choice.STRATA, FORWARD, strata.lattice.ADAPTER)),
                    goals_m=[p["selected_goal_m"], goal], ticks=[64,64], shared_registration=reg["sha256"],
                    history_sha256=io.digest(hist), training_sha256=io.digest(train), payload_kg=p["payload_kg"],
                    caps=p["caps"], limits=p["limits"], rates_hz=p["rates_hz"], models=[policy["model_sha256"],model["sha256"]])
    seal = io.digest(protocol)
    records = []
    for arm, _, initial, ident in starts:
        start = dict(identity=ident, release_sha256=io.digest(initial))
        first, = (row for row in original["rows"] if row["start"] == start)
        baseline, = (row for row in control["rows"] if row["start"] == start)
        evidence, state = shared_release(first, reg, initial)
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        delta = [g-t for g,t in zip(goal,tool,strict=True)]
        gap = min(math.dist(delta, lesson["delta_m"]) for lesson in train)
        eligible = gap >= .004
        try:
            relay.sim.axis.edge.reject_overlap(goal,tool,hist)
        except ValueError:
            eligible = False
        start2 = dict(identity=ident,release_sha256=io.digest(state))
        body = dict(h["body"], starts=[start2], sequence_sha256=seal, predecessor_trace_sha256=evidence["frozen"]["trace"])
        registration = dict(body=body,sha256=io.digest(body))
        row = strata.previous.execute((arm,tool,state,ident),registration,query,model,donor,prep) if eligible else None
        branches = {}
        for label, model_key in (("frozen","model_sha256"),("combined","combined_model_sha256")):
            verdict = forward.choice.outcome(row["policies"][label],row,p[model_key],body,registration["sha256"],state) if row else None
            branches[label] = dict(first=evidence[label],second=verdict,second_status=verdict["status"] if verdict else "excluded",
                                   route_passed=bool(verdict and verdict["passed"]),forward_route_passed=baseline["branches"][label]["route_passed"])
        records.append(dict(start=start,state=state,tool_m=tool,training_delta_gap_m=gap,eligible=eligible,
                            successor_registration=registration,successor=row,branches=branches))
    return dict(schema="daedalus.lattice_to_high.v1",protocol=protocol,protocol_sha256=seal,rows=records,
                new_plant_runs=sum(w["run"] is not None for r in records if r["successor"] for w in r["successor"]["executions"].values()),
                scope="Reused synthetic datums and commissioning states. Reverse order chosen after forward-route failure. "
                      "Two seconds per mark. Algebraic beam at sampled states; commissioning, payload, and controller unchanged.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
