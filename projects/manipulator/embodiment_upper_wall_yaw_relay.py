"""Complete the discrete wall grid with one reproduced yaw release and fixed relay."""
from . import embodiment_upper_wall_yaw_indicator as indicator
from core.assembly import forward_kinematics

prior, lower = indicator.prior, indicator.lower
io, relay = indicator.io, indicator.prior.relay
YAW = ("embodiment-upper-wall-yaw-indicator-v1.json","10aa6444304cff0d966ee96623001dbce2c85798223dfc33bfacf20932ad58f9")
LOWER_RELAY = ("embodiment-lower-wall-yaw-relay-v1.json","b23c7758c5568b606a72d245ce1b4bccf2ac41c727598fc9ba9b433e1c3dc1c9")


def audit():
    refs=(YAW,prior.UPPER,indicator.CONTROL,LOWER_RELAY,lower.TARGET,relay.RESET,relay.SOCKET,relay.MID,
          relay.socket.CONTROL,indicator.yaw.source.parent.PREP,indicator.yaw.source.NOMINAL)
    yaw,plant,original,low,nominal,reset,sockets,mid,excluded,prep,donor=map(io.pinned,refs)
    p=nominal["registration"]["body"]
    goal=p["selected_goal_m"]
    hist,train,query,_,policy,reg_donor,reg_prep=relay.socket.previous.registry()
    append=prior.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extra.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    if (io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]
            or io.digest(p)!=nominal["registration"]["sha256"] or p["ticks"]!=64 or p["rates_hz"]!=[32,256]
            or p["payload_kg"]!=.15 or goal!=original["goal_m"] or goal!=low["goal_m"]
            or any(p[k]!=policy[k] or p[k]!=yaw["task_protocol"][k] for k in ("caps","limits","payload_kg","model_sha256"))
            or reg_donor!=donor or reg_prep!=prep or yaw["reset"]!=reset["protocol"]["reset"]
            or yaw["identity"]!=plant["identity"] or yaw["section_mm"]!=list(prior.upper.SECTION)):
        raise ValueError("Different reset, plant or registered relay protocol")
    bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),yaw["section_mm"])
    if geo.properties(arm)!=plant["properties"] or not arm.within_limits(yaw["reset"]["q_rad"],tol=0):
        raise ValueError("Invalid upper-wall plant or reset")
    stock=relay.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    phases,state=prior.commission(arm,stock,yaw,prep)
    row=registration=None
    status="blocked_commissioning"
    if state is not None:
        start=(arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,yaw["identity"])
        fixed,=[c for c in relay.register([start],hist,train,p)["body"]["candidates"] if c["goal_m"]==goal]
        body=dict(p,starts=[dict(identity=start[3],release_sha256=io.digest(state))],candidates=[fixed],
                  selected_goal_m=goal if fixed["eligible"] else None,order="One fixed registered relay corner")
        registration=dict(body=body,sha256=io.digest(body))
        row,=relay.socket.execute(registration,[start],query,donor,prep)
        prior.lower.validate(row,registration,yaw,state)
        status=row["status"]
    nom,=[r for r in reset["rows"] if r["wall_mm"]==3.60]
    comp,=[r for r in nominal["rows"] if r["start"]["identity"]==nom["identity"]]
    metrics=(row["assessment"]["metrics"] if row else None) or {}
    return dict(schema="daedalus.upper_wall_yaw_relay.v1",sources=dict(refs),offset_um=10,identity=yaw["identity"],
                goal_m=goal,phases=phases,release=state,release_sha256=io.digest(state) if state else None,
                registration=registration,result=row,status=status,
                change_from_nominal=prior.lower.original.contrasts.difference(comp["assessment"]["metrics"],metrics),
                scope="Fixed synthetic relay from a reproduced independent yaw commissioning release. "
                      "Discrete wall samples at three gauges do not bound continuous manufacturing tolerances.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
