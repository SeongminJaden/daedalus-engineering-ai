"""Geometry-first relay-cover corner selection on two fresh simulated commissioning releases."""
import itertools
import math
from core.assembly import forward_kinematics
from . import embodiment_socket_registration as socket

cap,io,sim=socket.cap,socket.io,socket.sim
RESET=("embodiment-independent-reset-pair-v1.json","f6c1f915fb7add178ed569c113a840ce17c10c004f16b7777969528138134406")
SOCKET=("embodiment-socket-registration-v1.json","687fb973a8575d8441e9bf6d513b2a9c98f6d750d9ece660e1cfd0a42f92d9cf")
MID=("embodiment-socket-midpoint-control-v1.json","318b3165039dc4246d933ac2852015bdb8bab62ae12720d4a6bbc61a338830c9")
CENTER_MM=(446,137,50)
HALF_MM=12


def register(starts,hist,train,protocol):
    candidates=[]
    for offsets in itertools.product((-HALF_MM,HALF_MM),repeat=3):
        goal=[(x+d)/1000 for x,d in zip(CENTER_MM,offsets,strict=True)]
        spacing,=cap.parent.gate.prior.rack.separation([goal],hist,train)
        checks=[]
        for arm,tool,state,ident in starts:
            delta=[g-t for g,t in zip(goal,tool,strict=True)]
            gap=min(math.dist(delta,r["delta_m"]) for r in train)
            try:
                sim.axis.edge.reject_overlap(goal,tool,hist)
                overlap=False
            except ValueError:
                overlap=True
            center,radius=socket._reach_sphere(arm)
            excess=math.dist(goal,center)-radius
            checks.append(dict(identity=ident,release_sha256=io.digest(state),tool_m=tool,training_delta_gap_m=gap,
                               overlap=overlap,reach_excess_m=excess,eligible=bool(gap>=.004 and not overlap and excess<=0)))
        candidates.append(dict(goal_m=goal,spacing=spacing,checks=checks,eligible=spacing["eligible"] and all(r["eligible"] for r in checks)))
    body=dict(protocol,candidates=candidates,selected_goal_m=next((r["goal_m"] for r in candidates if r["eligible"]),None))
    return dict(body=body,sha256=io.digest(body))


def audit():
    reset,sockets,mid,excluded=map(io.pinned,(RESET,SOCKET,MID,socket.CONTROL))
    hist,train,query,_,p,donor,prep=socket.previous.registry()
    append=cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    previous=sockets["registration"]["body"]
    if (io.digest(hist)!=previous["history_sha256"] or io.digest(train)!=previous["training_exclusion_sha256"] or
            io.digest(previous)!=sockets["registration"]["sha256"] or io.digest(reset["protocol"])!=reset["protocol_sha256"]):
        raise ValueError("Changed history or commissioning source")
    extras=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in previous["candidates"] for r in c["checks"]]
    extras.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    starts=[]
    for d in reset["rows"]:
        state=cap.verify_release(dict(release=d["release"],phases={k:dict(v,released=not v["failures"]) for k,v in d["phases"].items()}))
        ident=d["identity"]
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,d["wall_mm"]))
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if (geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or not arm.within_limits(state["q_rad"],tol=0.)
                or io.digest(state)!=d["release_sha256"] or tool!=d["result"]["tool_m"]):
            raise ValueError("Wrong commissioned release or geometry")
        extras.append(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=tool))
        starts.append((arm,tool,state,ident))
    hist=append(hist,extras)
    protocol=dict(family="relay-cover corner inspection",center_mm=CENTER_MM,half_extent_mm=HALF_MM,
                  frame="arm base",order="lexicographic XYZ; first jointly eligible",sources=dict((RESET,SOCKET,MID,socket.CONTROL)),
                  history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),model_sha256=p["model_sha256"],
                  ticks=64,payload_kg=p["payload_kg"],rates_hz=p["rates_hz"],caps=p["caps"],limits=p["limits"],
                  starts=[dict(identity=ident,release_sha256=io.digest(state)) for _,_,state,ident in starts])
    registration=register(starts,hist,train,protocol)
    rows=socket.execute(registration,starts,query,donor,prep)
    eligible=[r["start"]["identity"] for r in rows if r["assessment"]["passed"] is True]
    return dict(schema="daedalus.relay_cover_transfer.v1",registration=registration,rows=rows,
                selected_design=min(eligible,key=lambda i:i["mass_kg"]) if eligible else None,
                scope="One geometry-selected synthetic fixture corner. Separate commissioning from older releases; "
                      "the paired yaw reset and policy are shared with the preceding indicator experiment. No contact sensing.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
