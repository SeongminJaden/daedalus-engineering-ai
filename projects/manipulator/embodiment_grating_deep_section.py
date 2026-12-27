"""Single taller forearm section on two archived donor postures, with physical gates."""
import math
from core.assembly import forward_kinematics
from . import embodiment_grating_posture_choice as previous

io, prior, source = previous.io, previous.prior, previous.source
POSTURES = ("embodiment-grating-posture-choice-v1.json","72550d352816d5c5cf67b9a6df2364dd068ae156bd5a4651f9fe19412937f3a3")
SECTION_MM = (40,90,3.5)


def endpoint(arm,props,elbow,q,goal,mass,limits,stock):
    hold = prior.gravity.static_at(arm,props["beam"],elbow,q,mass)
    pairs = stock(dict(tick=0,q_rad=q))["pairs"]
    if len(pairs)!=10:
        raise ValueError("Missing nonadjacent stock pairs")
    tool = forward_kinematics(arm,q).tool_position().tolist()
    error = math.dist(tool,goal)
    checks = dict(travel=bool(arm.within_limits(q,tol=0.)),position=error<=.0001,
                  stock=all(p["status"]=="positive_gap" for p in pairs),
                  **{k:hold[k]<=cap for k,cap in limits.items()})
    return dict(q_rad=q,tool_m=tool,goal_error_m=error,hold=hold,pairs=pairs,checks=checks,passed=all(checks.values()))


def audit():
    past,grating = map(io.pinned,(POSTURES,prior.ARCHIVE))
    _,p,starts,_,_ = source.prepare()
    if io.digest(p)!=grating["target"]["protocol_sha256"] or p["selected_goal_m"]!=past["goal_m"] or p["payload_kg"]!=past["payload_kg"]:
        raise ValueError("Task, payload or release changed")
    geo = source.relay.sim.source.transfer.wall
    cases = []
    for (donor,start_tcp,state,ident),record in zip(starts,past["rows"],strict=True):
        original = record["attempts"][0]
        if record["selected"] is not None or original["seed_name"]!="carried" or record["start"]!=dict(identity=ident,release_sha256=io.digest(state)):
            raise ValueError("Unmatched failed donor control")
        old = geo.properties(donor)
        if old["design_sha256"]!=ident["arm_sha256"]:
            raise ValueError("Wrong donor assembly")
        revised = geo.section_arm(donor,SECTION_MM)
        new = geo.properties(revised)
        mass = ident["mass_kg"]+(new["beam"]["mass_kg"]-old["beam"]["mass_kg"])
        new_ident = dict(ident,mass_kg=mass,arm_sha256=new["design_sha256"])
        stock = prior.gravity.source.stock_evaluator(revised)
        elbow, = (i for i,j in enumerate(revised.actuated_joints()) if j.child=="forearm")
        end = original["ik"]["retarget_q_rad"]
        poses = {name:endpoint(revised,new,elbow,q,goal,p["payload_kg"],past["limits"],stock)
                 for name,q,goal in (("start",state["q_rad"],start_tcp),("end",end,p["selected_goal_m"]))}
        if poses["start"]["tool_m"]!=start_tcp or poses["end"]["tool_m"]!=original["world_tcp_m"]:
            raise ValueError("Changed section moved a joint or tool frame")
        gates = dict(mass=mass<=p["caps"]["mass_kg"],stationary_start=poses["start"]["passed"],stationary_end=poses["end"]["passed"])
        forecast = None
        if all(gates.values()):
            forecast = source.strip.cap.timing.forecast(revised,state,end,new_ident,p["caps"],p["limits"],p["payload_kg"],p["ticks"])
        cases.append(dict(donor=record["start"],candidate=new_ident,donor_props=old,candidate_props=new,
                          donor_endpoint_load=original["loads"],issued_command_m=record["issued_command_m"],
                          poses=poses,gates=gates,forecast=forecast,actual_execution=None))
    if len({c["candidate"]["arm_sha256"] for c in cases})!=1:
        raise ValueError("Expected one common revised assembly")
    return dict(schema="daedalus.grating_deep_section.v1",sources=dict((POSTURES,prior.ARCHIVE)),section_mm=SECTION_MM,
                envelope_mm=[40,90],material_id=revised.link("forearm").genome.material_id,payload_kg=p["payload_kg"],
                original_limits=p["limits"],caps=p["caps"],goal_m=p["selected_goal_m"],model_sha256=p["models"][1],cases=cases,
                scope="One hypothetical rectangular hollow section; installation allowance increases height by 10 mm. "
                      "Two prescribed donor states for one new design. Ten arm stock pairs at endpoints; fixture packaging, "
                      "stock availability, mounting, changed-plant commissioning and achieved motion remain unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
