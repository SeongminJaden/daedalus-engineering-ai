"""Paired frozen-policy transfer from commissioned tolerance endpoints and combined model to a preregistered stepped gauge block."""
import math
from . import embodiment_upper_wall_yaw_relay as grid
from core.assembly import forward_kinematics
from . import embodiment_combined_lesson_adapter as lesson

io,relay=grid.io,grid.relay
BOBBIN=("embodiment-bobbin-rack-transfer-v1.json","30025873b28d2f284ff020b5021709a4f7afc9bf850980c30074ad2064640c67")
ADAPTER=("embodiment-combined-lesson-adapter-v1.json","a1d43b2bd778bf80e74c0c62fe75becc88fcb61b9a49345d5b8e8aaffcdc4a8b")
EJECTOR=("embodiment-ejector-plate-transfer-v1.json","c4efc9f800fc46dbdf3f82681fe793a6edee95ea58de90dc86930b299f323f76")
MARKS_MM=tuple((455,224+6*i,77-7*i) for i in range(5))
UPPER_RELAY=("embodiment-upper-wall-yaw-relay-v1.json","e6d71910df87de1a9af07b63098810163bd3659a09199fd1dc681737e4c17d5d")


def register(starts,hist,train,protocol):
    rows=[]
    for xyz in protocol["marks_mm"]:
        goal=[v/1000 for v in xyz]
        spacing,=relay.cap.parent.gate.prior.rack.separation([goal],hist,train)
        checks=[]
        for arm,tool,state,ident in starts:
            delta=[g-t for g,t in zip(goal,tool,strict=True)]
            gap=min(math.dist(delta,r["delta_m"]) for r in train)
            center,radius=relay.socket._reach_sphere(arm)
            excessive=math.dist(center,goal)-radius
            try:
                relay.sim.axis.edge.reject_overlap(goal,tool,hist)
                overlap=False
            except ValueError:
                overlap=True
            checks.append(dict(identity=ident,tool_m=tool,release_sha256=io.digest(state),training_delta_gap_m=gap,
                               historical_overlap=overlap,outer_reach_excess_m=excessive,
                               eligible=bool(gap>=.004 and not overlap and excessive<=0 and arm.within_limits(state["q_rad"],tol=0))))
        rows.append(dict(goal_m=goal,spacing=spacing,checks=checks,eligible=spacing["eligible"] and all(r["eligible"] for r in checks)))
    body=dict(protocol,candidates=rows,selected_goal_m=next((r["goal_m"] for r in rows if r["eligible"]),None))
    return dict(body=body,sha256=io.digest(body))


def audit():
    refs=(grid.lower.YAW,grid.YAW,grid.indicator.prior.UPPER,grid.indicator.lower.indicator.LOW,
          grid.lower.TARGET,relay.RESET,relay.SOCKET,relay.MID,relay.socket.CONTROL,grid.LOWER_RELAY,UPPER_RELAY,
          grid.indicator.lower.indicator.PREVIOUS,grid.indicator.CONTROL)
    lo,hi,hi_plant,lo_plant,old,reset,sockets,mid,excluded,lo_relay,hi_relay,lo_original,hi_original=map(io.pinned,refs)
    hist,train,query,_,policy,donor,prep=relay.socket.previous.registry()
    append=relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    goal=reset["protocol"]["task_goal_m"]
    extra.extend(dict(goal_m=goal,tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    p=old["registration"]["body"]
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]:
        raise ValueError("Different frozen exclusion bank")
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in p["candidates"] for r in c["checks"]]
    for doc in (lo,hi,lo_plant,hi_plant):
        extra.append(dict(goal_m=goal,tool_m=doc["result"]["tool_m"]))
    for doc in (lo_relay,hi_relay,lo_original,hi_original):
        c,=doc["registration"]["body"]["candidates"]
        extra.append(dict(goal_m=c["goal_m"],tool_m=c["checks"][0]["tool_m"]))
    hist=append(hist,extra)
    bobbin=io.pinned(BOBBIN)
    earlier=bobbin["registration"]["body"]
    if (io.digest(earlier)!=bobbin["registration"]["sha256"] or earlier["history_sha256"]!=io.digest(hist)
            or earlier["training_exclusion_sha256"]!=io.digest(train) or earlier["model_sha256"]!=policy["model_sha256"]):
        raise ValueError("Changed preceding task bank or learned model")
    hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in earlier["candidates"] for r in c["checks"]])
    flange=io.pinned(lesson.FLANGE)["registration"]
    f=flange["body"]
    adapted=io.pinned(ADAPTER)
    model=adapted["model"]
    if (io.digest(f)!=flange["sha256"] or f["history_sha256"]!=io.digest(hist)
            or f["training_exclusion_sha256"]!=io.digest(train) or io.digest(model["body"])!=model["sha256"]
            or model["body"]["parent_sha256"]!=p["model_sha256"] or model["body"]["training_count"]!=30
            or io.digest(adapted["protocol"])!=adapted["protocol_sha256"]):
        raise ValueError("Different exclusion history or sealed model")
    additions=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in f["candidates"] for r in c["checks"]]
    additions.extend(adapted["protocol"]["cases"])
    hist=append(hist,additions)
    preceding=io.pinned(EJECTOR)["registration"]
    prior_protocol=preceding["body"]
    if (io.digest(prior_protocol)!=preceding["sha256"] or prior_protocol["history_sha256"]!=io.digest(hist)
            or prior_protocol["training_exclusion_sha256"]!=io.digest(train)
            or prior_protocol["combined_model_sha256"]!=model["sha256"]):
        raise ValueError("Changed ejector history or checkpoint")
    hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"])
                      for c in prior_protocol["candidates"] for r in c["checks"]])
    starts=[]
    for d,plant,control in ((lo,lo_plant,lo_relay),(hi,hi_plant,hi_relay)):
        state=relay.cap.verify_release(d)
        ident=d["identity"]
        bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),plant["section_mm"])
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if (geo.properties(arm)!=plant["properties"] or ident!=plant["identity"] or tool!=d["result"]["tool_m"]
                or control["result"]["start"]!=dict(identity=ident,release_sha256=io.digest(state))
                or any(d["task_protocol"][k]!=p[k] or p[k]!=policy[k] for k in ("caps","limits","payload_kg","model_sha256"))):
            raise ValueError("Unmatched release, dynamics or frozen policy")
        starts.append((arm,tool,state,ident))
    protocol=dict(family="stepped gauge-block tread centers",frame="arm base",marks_mm=MARKS_MM,
                  rule="Fixed x, 6 mm horizontal increments and 7 mm vertical drops. First eligible tread in index order; no retry.",
                  sources=dict((*refs,BOBBIN,lesson.FLANGE,ADAPTER,EJECTOR)),history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),
                  model_sha256=p["model_sha256"],combined_model_sha256=model["sha256"],payload_kg=p["payload_kg"],caps=p["caps"],limits=p["limits"],
                  rates_hz=p["rates_hz"],ticks=64,starts=[dict(identity=i,release_sha256=io.digest(s)) for _,_,s,i in starts])
    sealed=register(starts,hist,train,protocol)
    goal=sealed["body"]["selected_goal_m"]
    rows=[]
    for start in starts:
        arm,tool,state,ident=start
        record=dict(start=dict(identity=ident,release_sha256=io.digest(state)),policies={},executions={})
        if goal is None:
            for name in ("frozen","combined"):
                record["policies"][name]=dict(action=None,status="excluded",execution=None,physical_passed=None)
        else:
            base=query(tool,goal)
            extra=relay.cap.indicator.previous.infer(model,base,tool,goal)
            if extra is not base and extra["command_m"] is not None:
                extra=dict(extra,branch="combined_lesson_linear")
            for name,act in (("frozen",base),("combined",extra)):
                cmd=act["command_m"]
                key=None
                status=act["status"]
                passed=None
                if cmd is not None:
                    key=io.digest(dict(arm=ident,release=state,command_m=cmd,registration_sha256=sealed["sha256"]))
                    if key not in record["executions"]:
                        body=dict(sealed["body"],starts=[record["start"]])
                        witness,=relay.socket.execute(dict(body=body,sha256=io.digest(body)),[start],lambda *_:act,donor,prep)
                        record["executions"][key]=witness
                    witness=record["executions"][key]
                    status=witness["status"]
                    passed=witness["assessment"]["passed"]
                record["policies"][name]=dict(action=act,status=status,execution=key,physical_passed=passed)
        rows.append(record)
    return dict(schema="daedalus.stepped_gauge_transfer.v1",registration=sealed,rows=rows,
                unique_plant_runs=sum(w["run"] is not None for row in rows for w in row["executions"].values()),
                scope="Exploratory authored synthetic fixture; target held apart from registered model lessons and prior development requests. "
                      "Shared yaw commissioning with the development grid. Unique plant runs keyed by release, assembly and command; "
                      "model abstention leaves physical success unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
