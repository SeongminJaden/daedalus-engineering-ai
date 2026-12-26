"""Test a fixed two-stage Cartesian supervisor against the single-query socket control."""
import math
from core.assembly import forward_kinematics
from . import embodiment_socket_registration as socket
from .embodiment_guide_rail_wall_sequence import handoff

io,cap,sim = socket.io,socket.cap,socket.sim
SOURCE=("embodiment-socket-registration-v1.json","687fb973a8575d8441e9bf6d513b2a9c98f6d750d9ece660e1cfd0a42f92d9cf")


def stage(arm,state,ident,goal,hist,train,query,donor,prep,protocol):
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    delta=[g-t for g,t in zip(goal,tool,strict=True)]
    training_gap=min(math.dist(delta,r["delta_m"]) for r in train)
    spacing,=cap.parent.gate.prior.rack.separation([goal],hist,train)
    try:
        sim.axis.edge.reject_overlap(goal,tool,hist)
        overlap=False
    except ValueError:
        overlap=True
    start=dict(identity=ident,release_sha256=io.digest(state))
    eligible=spacing["eligible"] and training_gap>=.004 and not overlap
    body=dict(starts=[start],ticks=32,payload_kg=protocol["payload_kg"],caps=protocol["caps"],limits=protocol["limits"],
              candidates=[dict(goal_m=goal,eligible=eligible)],selected_goal_m=goal if eligible else None)
    if eligible:
        row,=socket.execute(dict(body=body,sha256=io.digest(body)),[(arm,tool,state,ident)],query,donor,prep)
    else:
        assessment=cap.parent.replay.guide.mark(goal,"excluded_waypoint",None,None,dict(donor,identity=ident,release=state))
        row=dict(start=start,status="excluded_waypoint",action=None,ik=None,forecast=None,run=None,assessment=assessment)
    return dict(goal_m=goal,tool_m=tool,training_delta_gap_m=training_gap,spacing=spacing,historical_overlap=overlap,
                row=row),handoff(row["run"],row["assessment"])


def audit():
    control=io.pinned(SOURCE)
    p=control["registration"]["body"]
    hist,train,query,roster,_,donor,prep=socket.previous.registry()
    excluded=io.pinned(socket.CONTROL)
    hist=cap.parent.gate.prior.rack.ferrule.append_history(hist,[
        dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    if (io.digest(p)!=control["registration"]["sha256"] or io.digest(hist)!=p["history_sha256"]
            or io.digest(train)!=p["training_exclusion_sha256"] or p["ticks"]!=64):
        raise ValueError("Changed registration")
    target=p["selected_goal_m"]
    protocol=dict(parent=SOURCE,parent_registration_sha256=control["registration"]["sha256"],goal_m=target,
                  ticks=[32,32],model_sha256=p["model_sha256"],starts=p["starts"],caps=p["caps"],
                  limits=p["limits"],payload_kg=p["payload_kg"],rule="midpoint of own release TCP and selected socket; then socket")
    seal=io.digest(protocol)
    branches=[]
    for (wall,d),registered,old in zip(roster,p["starts"],control["rows"],strict=True):
        state=cap.verify_release(d)
        ident=d["identity"]
        if registered!=dict(identity=ident,release_sha256=io.digest(state)) or old["status"]!="abstained":
            raise ValueError("Different direct control")
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,wall))
        if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
            raise ValueError("Different geometry")
        start=forward_kinematics(arm,state["q_rad"]).tool_position()
        midpoint=[float((x+y)/2) for x,y in zip(start,target,strict=True)]
        legs=[]
        for g in (midpoint,target):
            if state is None:
                legs.append(dict(goal_m=g,status="blocked_predecessor",row=None))
            else:
                evidence,state=stage(arm,state,ident,g,hist,train,query,donor,prep,protocol)
                legs.append(dict(evidence,status=evidence["row"]["status"]))
        branches.append(dict(wall_mm=wall,direct=old["action"],legs=legs,completed=state is not None))
    return dict(schema="daedalus.socket_midpoint_control.v1",protocol=protocol,protocol_sha256=seal,branches=branches,
                scope="Reused synthetic socket and pinned exclusion bank. Planner assigns subgoals; only frozen policy issues commands.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
