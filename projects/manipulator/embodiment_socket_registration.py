"""Geometry-only registration of one socket before paired frozen-policy inference."""
import math
from core.assembly import forward_kinematics
from . import embodiment_switch_datum_pair as previous
from .embodiment_ik import _reach_sphere

cap,io,sim = previous.cap,previous.io,previous.sim
CONTROL = ("embodiment-switch-datum-pair-v1.json","7b6e40dfd3e56a40b451c86073e4ad115178d8c43040dc0ee9597a154fd9656c")
SOCKETS_MM = tuple((410,209+20*i,52) for i in range(1,5))


def register(hist,train,starts,protocol):
    candidates = []
    for xyz in SOCKETS_MM:
        goal = [mm/1000 for mm in xyz]
        spacing, = cap.parent.gate.prior.rack.separation([goal],hist,train)
        checks = []
        for arm,tool,state,ident in starts:
            delta = [g-t for g,t in zip(goal,tool)]
            training_gap = min(math.dist(delta,r["delta_m"]) for r in train)
            try:
                sim.axis.edge.reject_overlap(goal,tool,hist)
                overlap = False
            except ValueError:
                overlap = True
            center,radius = _reach_sphere(arm)
            excess = math.dist(center,goal)-radius
            within = bool(arm.within_limits(state["q_rad"],tol=0.))
            checks.append(dict(arm_sha256=ident["arm_sha256"],tool_m=tool,training_delta_gap_m=training_gap,
                               historical_overlap=overlap,outer_reach_excess_m=excess,start_within_limits=within,
                               eligible=bool(training_gap>=.004 and not overlap and excess<=0 and within)))
        candidates.append(dict(goal_m=goal,spacing=spacing,checks=checks,
                               eligible=spacing["eligible"] and all(r["eligible"] for r in checks)))
    selected = next((r["goal_m"] for r in candidates if r["eligible"]),None)
    body = dict(protocol,candidates=candidates,selected_goal_m=selected)
    return dict(body=body,sha256=io.digest(body))


def execute(registration,starts,query,donor,prep):
    p=registration["body"]
    if io.digest(p)!=registration["sha256"] or p["selected_goal_m"]!=next(
            (r["goal_m"] for r in p["candidates"] if r["eligible"]),None):
        raise ValueError("Changed socket registration")
    goal=p["selected_goal_m"]
    rows=[]
    for (arm,tool,state,ident),start in zip(starts,p["starts"],strict=True):
        if start!=dict(identity=ident,release_sha256=io.digest(state)):
            raise ValueError("Changed commissioned release")
        status="no_eligible_socket"
        action=ik=forecast=run=None
        if goal is not None:
            action=query(tool,goal)
            status=action["status"]
            if action["command_m"] is not None:
                ik=sim.source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                status="ik_failed"
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    end=ik["retarget_q_rad"]
                    forecast=cap.timing.forecast(arm,state,end,ident,p["caps"],p["limits"],p["payload_kg"],p["ticks"])
                    status="forecast_withheld"
                    if forecast["allow"]:
                        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                        run=cap.loaded.movement(arm,arm,stock,state,end,goal,p["ticks"],ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
                        if any(run["trace"][0][k]!=v for k,v in state.items()):
                            raise ValueError("Discontinuous achieved start")
                        status=action["status"]
        assessment=cap.parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
        rows.append(dict(start=start,status=status,action=action,ik=ik,forecast=forecast,run=run,assessment=assessment))
    return rows


def audit():
    hist,train,query,roster,p,donor,prep=previous.registry()
    old=io.pinned(CONTROL)
    if (old["protocol_sha256"]!=io.digest(old["protocol"]) or old["protocol"]["history_sha256"]!=io.digest(hist)
            or old["protocol"]["training_exclusion_sha256"]!=io.digest(train)):
        raise ValueError("Changed comparison universe")
    hist=cap.parent.gate.prior.rack.ferrule.append_history(hist,[
        dict(goal_m=old["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in old["rows"]])
    starts=[]
    for wall,d in roster:
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,wall))
        state=cap.verify_release(d)
        if geo.properties(arm)["design_sha256"]!=d["identity"]["arm_sha256"]:
            raise ValueError("Changed arm")
        starts.append((arm,forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),state,d["identity"]))
    protocol=dict(family="four-socket rail",sockets_mm=SOCKETS_MM,parent_archive=CONTROL,
                  sources=old["protocol"]["sources"],history_sha256=io.digest(hist),
                  training_exclusion_sha256=io.digest(train),model_sha256=p["model_sha256"],rates_hz=p["rates_hz"],
                  payload_kg=p["payload_kg"],ticks=p["ticks"],caps=p["caps"],limits=p["limits"],
                  starts=[dict(identity=i,release_sha256=io.digest(s)) for _,_,s,i in starts])
    registration=register(hist,train,starts,protocol)
    rows=execute(registration,starts,query,donor,prep)
    passing=[r["start"]["identity"] for r in rows if r["assessment"]["passed"] is True]
    return dict(schema="daedalus.socket_registration.v1",registration=registration,rows=rows,
                selected_design=min(passing,key=lambda d:d["mass_kg"]) if passing else None,
                scope="One geometry-selected synthetic socket, outer reach bound only. Minimum mass among gated passes.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
