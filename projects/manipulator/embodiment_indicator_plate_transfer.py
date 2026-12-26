"""Fresh indicator-plate target for two frozen policies from paired achieved rail endpoints."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_terminal_block_icosahedron as previous

station,io,sim,parent,source = previous.station,previous.io,previous.sim,previous.parent,previous.source
MODEL = ("embodiment-terminal-block-icosahedron-v1.json","71cf9424da4b1c3a5e2fb788ef7c1af694528f4b349080262d6f8f9ca6765f72")
TASK = dict(family="reversing_dog_indicator_plate",frame="robot_base",origin_mm=[448,174,91],stud_pitch_x_mm=24,
            studs=2,rule="first eligible stud in increasing x",ticks=32,runs_max=4)


def select(bank,training,tools):
    rows=[]
    for i in range(TASK["studs"]):
        x,y,z=TASK["origin_mm"]
        goal=[(x+i*TASK["stud_pitch_x_mm"])/1000,y/1000,z/1000]
        spatial,=parent.gate.prior.rack.separation([goal],bank,training)
        requests=[]
        for tool in tools:
            gap=min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in training)
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
                overlap=False
            except ValueError:
                overlap=True
            requests.append(dict(gap_m=gap,overlap=overlap))
        eligible=len(requests)==2 and spatial["eligible"] and all(not r["overlap"] and r["gap_m"]>=.004 for r in requests)
        rows.append(dict(goal_m=goal,spacing=spatial,requests=requests,eligible=eligible))
    return rows,next((r["goal_m"] for r in rows if r["eligible"]),None)


def evaluate(arm,stock,state,goal,action,donor,identity,prep):
    status=action["status"]
    ik=forecast=run=None
    if action["command_m"] is not None:
        ik=sim.source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]=="reached" and ik["within_joint_limits"]:
            end=ik["retarget_q_rad"]
            forecast=parent.gate.predict(arm,state,end,dict(donor,identity=identity),TASK["ticks"])
            if forecast["allow"]:
                run=parent.gate.dynamics.movement(arm,stock,state,end,goal,TASK["ticks"],identity["inertia_kg_m2"],prep)
            else:
                status="forecast_withheld"
        else:
            status="ik_failed"
    return dict(ik=ik,forecast=forecast,run=run,assessment=parent.replay.guide.mark(goal,status,forecast,run,
                dict(donor,release=state,identity=identity)))


def audit():
    gate=parent.gate
    refs=(MODEL,previous.EVALUATION,station.SEQUENCE,source.NOMINAL,station.lessons.prior.parent.aspect.PRIOR,
          station.lessons.EVALUATION,station.lessons.prior.EXCLUDED,gate.DRAWER,source.parent.PREP,gate.prior.CABLE,
          source.base.ADAPTER,parent.replay.guide.dev.replay.ADAPTER,station.LESSONS,station.lessons.prior.parent.CALIBRATION)
    artifact,old,seq,donor,clip,bore,excluded,drawer,prep,cable,axial,diag,rotated,cal=map(io.pinned,refs)
    model=artifact["model"]
    hist=previous.history(seq,donor,clip,bore,excluded,drawer,cable)
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    docs={k:io.pinned((k,v)) for k,v in face["sources"].items()}
    prior_train=(trained["train_rows"]+axial["model"]["body"]["synthetic_equivalents"]+diag["model"]["body"]["added"]+
                 cable["training_rows"]+cal["training"]+clip["training"]+rotated["training"])
    p=old["protocol"]
    if (io.digest(hist)!=p["history_sha256"] or io.digest(prior_train)!=p["training_sha256"] or
            io.digest(artifact["training"])!=model["body"]["training_sha256"] or io.digest(model["body"])!=model["sha256"] or
            model["body"]["parent_sha256"]!=p["policy_sha256"] or cable["model"]["sha256"]!=p["policy_sha256"]):
        raise ValueError("Unmatched frozen models or exclusion registry")
    training=prior_train+artifact["training"]
    arms,states,tools=[],[],[]
    for b,oid,h in zip(seq["branches"],p["identities"],p["handoffs"],strict=True):
        state=station.sequence.handoff(b["second"]["run"],b["second"]["assessment"])
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(b["section_mm"]))
        if io.digest(state)!=h or geo.properties(arm)["design_sha256"]!=oid["arm_sha256"] or oid!=b["identity"]:
            raise ValueError("Changed matched achieved plant")
        arms.append(arm)
        states.append(state)
        tools.append(forward_kinematics(arm,state["q_rad"]).tool_position().tolist())
    hist=gate.prior.rack.ferrule.append_history(hist,[dict(goal_m=r["goal_m"],tool_m=t) for t in tools for r in p["roster"]])
    roster,goal=select(hist,training,tools)
    protocol=dict(task=TASK,roster=roster,goal_m=goal,history_sha256=io.digest(hist),training_sha256=io.digest(training),
                  models=[p["policy_sha256"],model["sha256"]],handoffs=p["handoffs"],identities=p["identities"],sources=dict(refs),
                  caps=p["caps"],limits=p["limits"],payload_kg=p["payload_kg"],rates_hz=p["rates_hz"])
    seal=io.digest(protocol)
    executions={}
    branches=[]
    for arm,state,tool,b in zip(arms,states,tools,seq["branches"],strict=True):
        modes={}
        if goal:
            stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            baseline=station.lessons.prior.parent.query(docs,trained,axial["model"],diag["model"],cable["model"],tool,goal)
            adapted=previous.infer(model,baseline,tool,goal)
            for mode,action in (("baseline",baseline),("adapted",adapted)):
                key=None
                if action["command_m"] is not None:
                    key=io.digest([seal,b["identity"],state,action["command_m"]])
                    if key not in executions:
                        executions[key]=evaluate(arm,stock,state,goal,action,donor,b["identity"],prep)
                modes[mode]=dict(action=action,execution_key=key)
        branches.append(dict(section_mm=b["section_mm"],tool_m=tool,handoff_sha256=io.digest(state),modes=modes,
                             status="evaluated" if goal else "no_eligible_target"))
    return dict(schema="daedalus.indicator_plate_transfer.v1",protocol=protocol,protocol_sha256=seal,branches=branches,
                executions=executions,scope="Geometry-only selection before frozen inference. One target maximum, reused achieved starts; "
                                          "fixture sensing and hardware are unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
