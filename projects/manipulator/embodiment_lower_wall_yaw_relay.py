"""One lower-wall relay control from the existing independent yaw commissioning hold."""
from . import embodiment_lower_wall_relay as lower
from . import embodiment_lower_wall_yaw_indicator as indicator
from core.assembly import forward_kinematics

io,relay,cap=lower.io,lower.relay,lower.cap
YAW=("embodiment-lower-wall-yaw-indicator-v1.json",
     "fa0762415897adcfbc95c71ffb53d7b63281d679ab810061efb916129c996c56")
TARGET=lower.coverage.four.split.stations.RELAY


def release_from(doc,reset,plant):
    if (doc["identity"]!=plant["identity"] or doc["protocol_sha256"]!=reset["protocol_sha256"]
            or doc["reset"]!=reset["protocol"]["reset"] or doc["task_protocol"]!=plant["task_protocol"]):
        raise ValueError("Different lower wall, reset or task lineage")
    state=cap.verify_release(doc)
    if (doc["release_sha256"]!=io.digest(state) or state==plant["release"] or
            any(state==r["release"] for r in reset["rows"])):
        raise ValueError("Wrong commissioning release")
    return state


def audit():
    refs=(YAW,TARGET,indicator.LOW,indicator.PREVIOUS,relay.RESET,relay.SOCKET,relay.MID,relay.socket.CONTROL)
    yaw,nominal,plant,original,reset,sockets,mid,excluded=map(io.pinned,refs)
    state=release_from(yaw,reset,plant)
    p=nominal["registration"]["body"]
    goal=p["selected_goal_m"]
    hist,train,query,_,policy,donor,prep=relay.socket.previous.registry()
    append=cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extra.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    if (io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]
            or io.digest(p)!=nominal["registration"]["sha256"] or goal!=original["goal_m"]
            or any(policy[k]!=p[k] for k in ("model_sha256","caps","limits","rates_hz","payload_kg"))
            or any(p[k]!=yaw["task_protocol"][k] for k in ("model_sha256","caps","limits","payload_kg"))):
        raise ValueError("Different registered task or policy")
    bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),plant["section_mm"])
    if geo.properties(arm)!=plant["properties"] or not arm.within_limits(state["q_rad"],tol=0):
        raise ValueError("Invalid changed plant or release")
    start=(arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,yaw["identity"])
    fixed,=[c for c in relay.register([start],hist,train,p)["body"]["candidates"] if c["goal_m"]==goal]
    body=dict(p,starts=[dict(identity=start[3],release_sha256=io.digest(state))],candidates=[fixed],
              selected_goal_m=goal if fixed["eligible"] else None,order="One fixed registered relay corner")
    registration=dict(body=body,sha256=io.digest(body))
    row,=relay.socket.execute(registration,[start],query,donor,prep)
    lower.validate(row,registration,yaw,state)
    control,=[r for r in nominal["rows"] if r["start"]["identity"]==reset["rows"][0]["identity"]]
    if reset["rows"][0]["wall_mm"]!=3.60:
        raise ValueError("Changed nominal comparator")
    metrics=row["assessment"]["metrics"] or {}
    diff=lower.original.contrasts.difference
    return dict(schema="daedalus.lower_wall_yaw_relay.v1",sources=dict(refs),goal_m=goal,registration=registration,
                offset_um=-10,commission=[yaw["phases"][k]["run"]["trace_sha256"] for k in ("movement","hold")],
                result=row,change_from_nominal=diff(control["assessment"]["metrics"],metrics),
                change_from_original_reset=diff(original["result"]["assessment"]["metrics"],metrics),
                scope="Single 150 g synthetic control launched from archived yaw commissioning hold. Separate fixture "
                      "execution from the indicator. A lower-wall point sample; upper wall and continuous tolerance are unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
