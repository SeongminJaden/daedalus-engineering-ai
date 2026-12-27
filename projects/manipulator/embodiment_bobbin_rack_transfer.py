"""Paired frozen-policy transfer from commissioned tolerance endpoints to an authored rack."""
import math
from . import embodiment_upper_wall_yaw_relay as grid
from core.assembly import forward_kinematics

io,relay=grid.io,grid.relay
MARKS_MM=((431,152,77),(441,152,77),(451,152,77))
UPPER_RELAY=("embodiment-upper-wall-yaw-relay-v1.json","e6d71910df87de1a9af07b63098810163bd3659a09199fd1dc681737e4c17d5d")


def register(starts,hist,train,protocol):
    rows=[]
    for xyz in MARKS_MM:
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
    protocol=dict(family="bobbin-rack axial inspection datums",frame="arm base",marks_mm=MARKS_MM,
                  rule="Fixed 10 mm pitch. Choose first jointly geometry-eligible mark before inference; no retry.",
                  sources=dict(refs),history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),
                  model_sha256=p["model_sha256"],payload_kg=p["payload_kg"],caps=p["caps"],limits=p["limits"],
                  rates_hz=p["rates_hz"],ticks=64,starts=[dict(identity=i,release_sha256=io.digest(s)) for _,_,s,i in starts])
    sealed=register(starts,hist,train,protocol)
    rows=relay.socket.execute(sealed,starts,query,donor,prep)
    return dict(schema="daedalus.bobbin_rack_transfer.v1",registration=sealed,rows=rows,
                denominator=len(starts),passes=sum(r["assessment"]["passed"] is True for r in rows),
                scope="New authored target family relative to the registered training and historical banks. Two development-grid "
                      "wall samples and their existing yaw commissioning releases. No training, reselection or population estimate.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
