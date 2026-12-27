"""Original-reset relay on the independently commissioned +10 µm wall."""
from . import embodiment_lower_wall_relay as lower
from . import embodiment_upper_wall_indicator as upper
from core.assembly import forward_kinematics

io,relay,cap=lower.io,lower.relay,lower.cap
UPPER=("embodiment-upper-wall-indicator-v1.json","fbbecd2ceeaa72de92e0c6d40dfa06428e4706dd9ba62ea2531db05765d668a5")
LOWER_RELAY=upper.prior.PREVIOUS


def commission(arm,stock,doc,prep):
    state=doc["reset"]
    phases={}
    case=prep["cases"]["short"]
    for name,ticks in (("movement",64),("hold",16)):
        phases[name]=None
        if state is None:
            continue
        run=cap.previous.commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,
                                            doc["identity"]["inertia_kg_m2"],prep)
        upper.prior.check_run(run,state,ticks,set())
        state,fail=upper.yaw.gated_phase(run,name,doc["task_protocol"]["caps"],doc["identity"]["mass_kg"])
        phases[name]=dict(run=run,failures=fail,released=state is not None)
        if state is not None and run["trace_sha256"]!=doc["phases"][name]["run"]["trace_sha256"]:
            raise ValueError("Commissioning trace differs from registered control")
    if state is not None and state!=cap.verify_release(doc):
        raise ValueError("Different achieved commissioning handoff")
    return phases,state


def audit():
    refs=(UPPER,LOWER_RELAY,lower.coverage.four.CONTROL,relay.RESET,relay.SOCKET,relay.MID,relay.socket.CONTROL,
          upper.yaw.source.parent.PREP,upper.yaw.source.NOMINAL)
    doc,low,nominal,reset,sockets,mid,excluded,prep,donor=map(io.pinned,refs)
    protocol=nominal["rows"]["3.60"]["registration"]["body"]
    goal=protocol["selected_goal_m"]
    hist,train,query,_,policy,reg_donor,reg_prep=relay.socket.previous.registry()
    append=cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extra.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    if (io.digest(hist)!=protocol["history_sha256"] or io.digest(train)!=protocol["training_exclusion_sha256"]
            or protocol["ticks"]!=64 or protocol["payload_kg"]!=.15 or protocol["rates_hz"]!=[32,256]
            or nominal["goal_m"]!=goal or low["goal_m"]!=goal or doc["section_mm"]!=list(upper.SECTION)
            or reg_prep!=prep or reg_donor!=donor or any(protocol[k]!=policy[k] or protocol[k]!=doc["task_protocol"][k]
                          for k in ("model_sha256","caps","limits","payload_kg"))):
        raise ValueError("Incompatible relay protocol")
    bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),doc["section_mm"])
    if geo.properties(arm)!=doc["properties"] or doc["identity"]["arm_sha256"]!=doc["properties"]["design_sha256"]:
        raise ValueError("Wrong upper-wall plant")
    stock=relay.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    phases,state=commission(arm,stock,doc,prep)
    registration=row=None
    status="blocked_commissioning"
    if state is not None:
        start=(arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,doc["identity"])
        fixed,=[c for c in relay.register([start],hist,train,protocol)["body"]["candidates"] if c["goal_m"]==goal]
        body=dict(protocol,starts=[dict(identity=start[3],release_sha256=io.digest(state))],candidates=[fixed],
                  selected_goal_m=goal if fixed["eligible"] else None)
        registration=dict(body=body,sha256=io.digest(body))
        row,=relay.socket.execute(registration,[start],query,donor,prep)
        lower.validate(row,registration,doc,state)
        status=row["status"]
    return dict(schema="daedalus.upper_wall_relay.v1",sources=dict(refs),offset_um=10,identity=doc["identity"],
                phases=phases,release=state,release_sha256=io.digest(state) if state else None,registration=registration,
                status=status,result=row,goal_m=goal,unobserved_upper_cells=["yaw_indicator","yaw_relay"],
                scope="One original-reset synthetic upper-wall relay control, from freshly reproduced commissioning. "
                      "Commissioning repetition verifies parity and counts as one release shared with the indicator.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
