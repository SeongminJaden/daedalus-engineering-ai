"""One original-reset relay execution at the measured minus-ten-micrometre wall."""
from . import embodiment_original_reset_relay as original
from . import embodiment_four_cell_wall_coverage as coverage
from core.assembly import forward_kinematics

io, relay, cap = original.io, original.relay, original.cap
CONTROL = ("embodiment-four-cell-wall-coverage-v1.json",
           "c1c02e6081558a029a106360f47f3ac5e7bb051f0f0211614c92b31d560221f5")
LOW = (coverage.LOW,coverage.walls.PINS[coverage.LOW])


def validate(row, registration, sample, state):
    body=registration["body"]
    start=dict(identity=sample["identity"],release_sha256=sample["release_sha256"])
    if (io.digest(body)!=registration["sha256"] or body["starts"]!=[start] or row["start"]!=start
            or io.digest(state)!=start["release_sha256"] or body["payload_kg"]!=.15 or body["ticks"]!=64):
        raise ValueError("Different actual plant, release or protocol")
    run=row["run"]
    if run is None:
        if row["assessment"]["metrics"] is not None or row["assessment"]["trace_sha256"] is not None:
            raise ValueError("Fabricated unobserved metrics")
    elif (run["ticks"]!=64 or len(run["trace"])!=65 or io.digest(run["trace"])!=row["assessment"]["trace_sha256"]
          or any(run["trace"][0][k]!=v for k,v in state.items()) or row["assessment"]["goal_m"]!=body["selected_goal_m"]):
        raise ValueError("Invalid original-reset relay trace")


def audit():
    prior,low,matched,nominal,sockets,mid,excluded,reset=map(io.pinned,(CONTROL,LOW,coverage.four.contrasts.MATCHED,
                                  coverage.four.CONTROL,relay.SOCKET,relay.MID,relay.socket.CONTROL,relay.RESET))
    sample=coverage.lower_evidence(low,matched)
    state=cap.verify_release(low)
    control=nominal["rows"]["3.60"]
    p=control["registration"]["body"]
    goal=nominal["goal_m"]
    hist,train,query,_,policy,donor,prep=relay.socket.previous.registry()
    append=cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extra.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    if (io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]
            or sample!=prior["lower_sample"] or goal!=p["selected_goal_m"] or io.digest(p)!=control["registration"]["sha256"]
            or any(policy[k]!=p[k] for k in ("model_sha256","caps","limits","payload_kg","rates_hz"))):
        raise ValueError("Changed source, target or inference protocol")
    bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),low["section_mm"])
    if geo.properties(arm)!=low["properties"] or not arm.within_limits(state["q_rad"],tol=0):
        raise ValueError("Wrong lower-wall plant or invalid starting pose")
    start=(arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,sample["identity"])
    fixed,=[c for c in relay.register([start],hist,train,p)["body"]["candidates"] if c["goal_m"]==goal]
    body=dict(p,starts=[dict(identity=start[3],release_sha256=io.digest(state))],candidates=[fixed],
              selected_goal_m=goal if fixed["eligible"] else None)
    registration=dict(body=body,sha256=io.digest(body))
    row,=relay.socket.execute(registration,[start],query,donor,prep)
    validate(row,registration,sample,state)
    comparison=original.contrasts.difference(control["result"]["assessment"]["metrics"],row["assessment"]["metrics"] or {})
    return dict(schema="daedalus.lower_wall_relay.v1",sources=dict((CONTROL,LOW,coverage.four.CONTROL,
                coverage.four.contrasts.MATCHED,relay.SOCKET,relay.MID,relay.socket.CONTROL,relay.RESET)),
                goal_m=goal,registration=registration,offset_um=-10,commission=sample["commission"],result=row,
                change_from_nominal=comparison,unobserved_lower_cells=["yaw_indicator","yaw_relay"],
                scope="Reused synthetic relay task from own original commissioning release. Single manufactured-wall sample; "
                      "no yaw-reset transfer, upper-wall measurement or continuous tolerance qualification.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
