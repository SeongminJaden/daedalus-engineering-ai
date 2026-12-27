"""Paired transfer of the sealed isotropic policy to an independently authored datum strip."""
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_route_equivariant_adapter as prior

io, relay, strata = prior.io,prior.relay,prior.strata
SOURCE = ("embodiment-route-equivariant-adapter-v1.json","7af55cbe24aa1ec3b8a37244bc789c4f0702c7d29e21a1bc22ecf03841d126bc")
MID = ("embodiment-lattice-midpoint-bridge-v1.json","a3007929ff5c0b857d73c8c09288d0f9134ded79907273db68acaf58ff90dde8")
PADS = tuple((390+15*i,230+10*i,120+5*i) for i in range(4))


def release(row, previous, start):
    arm,_,_,ident = start
    w = row["adapted"]
    run = w["run"]
    if (row["start"] != w["start"] or row["start"]["identity"] != ident
            or row["start"]["release_sha256"] != io.digest(previous["state"])
            or row["predecessor_trace_sha256"] != previous["branches"]["combined"]["first"]["trace"]
            or not run or io.digest(run["trace"]) != run["trace_sha256"] or run["trace_sha256"] != w["assessment"]["trace_sha256"]
            or w["assessment"]["passed"] is not True or not all(run["checks"].values()) or run["stop"] is not None
            or any(run["trace"][0][k] != v for k,v in previous["state"].items()) or run["trace"][-1]["tick"]!=64):
        raise ValueError("Missing verified achieved high-datum release")
    state = {k:run["trace"][-1][k] for k in prior.bridge.reverse.forward.FIELDS}
    return arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,ident


def audit():
    src,control,mid,levels,combined = map(io.pinned,(SOURCE,prior.bridge.REVERSE,MID,prior.bridge.reverse.forward.choice.STRATA,strata.lattice.ADAPTER))
    model = src["model"]
    if (model["sha256"] != io.digest(model["body"]) or model["body"]["parent_sha256"] != combined["model"]["sha256"]
            or model["sha256"] != src["protocol"]["model_sha256"]):
        raise ValueError("Changed adapter checkpoint")
    original,hist,train,refs = strata.lattice.geometry_inputs()
    starts = [release(s,r,i) for s,r,i in zip(src["route"],control["rows"],original,strict=True)]
    _,_,query,_,policy,donor,prep = relay.socket.previous.registry()
    # Append the registered marks, including the rejected midpoint and command-only test requests.
    old_goals = control["protocol"]["goals_m"]
    extras = [dict(goal_m=g,tool_m=t) for g in [*old_goals,levels["cases"]["45"]["registration"]["body"]["selected_goal_m"]]
              for _,t,_,_ in original]
    for r in control["rows"]:
        extras.extend(dict(goal_m=g,tool_m=r["tool_m"]) for g in (old_goals[1],mid["protocol"]["midpoint_m"]))
    forward = io.pinned(prior.bridge.reverse.FORWARD)
    extras.extend(dict(goal_m=old_goals[0],tool_m=b["tool_m"]) for r in forward["rows"]
                  for b in r["branches"].values() if "tool_m" in b)
    extras.extend(dict(goal_m=r["goal_m"],tool_m=[x/1000 for x in src["protocol"]["offline_test"]["origin_mm"]]) for r in src["offline"])
    hist = relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,extras)
    cells = [strata.lattice.evaluate(dict(strata.lattice.PLAN,origin_mm=pad,counts=[1,1,1]),starts,hist,train)["cells"][0] for pad in PADS]
    selected = next((c for c in cells if c["eligible"]),None)
    goal = [x/1000 for x in selected["xyz_mm"]] if selected else None
    protocol = dict(family="inclined micrometer stand witness pads",frame="arm base",pads_mm=PADS,
                    rule="First jointly geometry-eligible pad in ascending strip index; no replacements.",
                    sources=dict((SOURCE,prior.bridge.REVERSE,MID,prior.bridge.reverse.FORWARD,prior.bridge.reverse.forward.choice.STRATA,strata.lattice.ADAPTER)),
                    geometry_sources=refs,history_sha256=io.digest(hist),training_sha256=io.digest(train),cells=cells,
                    selected_goal_m=goal,candidates=[dict(goal_m=[x/1000 for x in c["xyz_mm"]],eligible=c["eligible"]) for c in cells],
                    starts=[dict(identity=i,release_sha256=io.digest(s)) for _,_,s,i in starts],
                    predecessor_traces=[r["adapted"]["run"]["trace_sha256"] for r in src["route"]],
                    models=[combined["model"]["sha256"],model["sha256"]],ticks=64,
                    **{k:policy[k] for k in ("rates_hz","limits","caps","payload_kg")})
    seal = io.digest(protocol)
    rows = []
    for start,receipt in zip(starts,protocol["starts"],strict=True):
        actions = {"combined":None,"isotropic":None}
        if goal is not None:
            t = start[1]
            base = cap.indicator.previous.infer(combined["model"],query(t,goal),t,goal)
            actions = dict(combined=base,isotropic=prior.infer(model,base,t,goal))
        cache = {}
        methods = {}
        for name,act in actions.items():
            key = passed = None
            status = act["status"] if act else "geometry_excluded"
            if act and act["command_m"] is not None:
                key = io.digest(dict(start=receipt,command_m=act["command_m"],protocol_sha256=seal))
                if key not in cache:
                    body = dict(protocol,starts=[receipt])
                    cache[key], = relay.socket.execute(dict(body=body,sha256=io.digest(body)),[start],lambda *_:act,donor,prep)
                status = cache[key]["status"]
                passed = cache[key]["assessment"]["passed"]
            methods[name] = dict(action=act,status=status,execution=key,physical_passed=passed)
        rows.append(dict(start=receipt,tool_m=start[1],methods=methods,executions=cache))
    return dict(schema="daedalus.micrometer_strip_transfer.v1",protocol=protocol,protocol_sha256=seal,rows=rows,
                unique_plant_runs=sum(w["run"] is not None for r in rows for w in r["executions"].values()),
                scope="One geometry-selected independent synthetic fixture target; same earlier achieved states, controllers and "
                      "frozen models. No fitting, physical micrometer sensing or general population inference.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
