"""Fixed icosahedral teacher curriculum and one evaluation on the reused terminal-block station."""
import itertools
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_terminal_block_station as station

io,sim,source,parent = station.io,station.sim,station.source,station.parent
EVALUATION = ("embodiment-terminal-block-station-v1.json","6c0a6f8153b56c379bae78813d34c43a089c660853eb274965b8cb95055de783")
PLAN = dict(family="icosahedral_translation_lessons",origin_mm=[305,-150,120],split="synthetic_train",
            lessons=12,radius_rule="circumsphere of registered 100 mm teaching cube",
            directions="cyclic permutations of (0,+/-1,+/-golden_ratio), normalized; no rotations",
            support="convex hull of twelve teacher observations",evaluation_runs_max=2)


def train(parent_sha):
    teacher = sim.source.radial.bc.teacher()
    radius = math.sqrt(3)*parent.gate.prior.calibration.TRAIN["half_width_mm"]/1000
    phi=(1+math.sqrt(5))/2
    origin=np.array(PLAN["origin_mm"])/1000
    rows=[]
    for axis in range(3):
        for a,b in itertools.product((-1,1),repeat=2):
            vertex=np.roll([0,a,b*phi],axis)
            delta=radius*vertex/np.linalg.norm(vertex)
            rows.append(dict(tool_m=origin.tolist(),goal_m=(origin+delta).tolist(),delta_m=delta.tolist(),
                             label_m=(teacher["gain"]*delta).tolist()))
    x,y=(np.array([r[k] for r in rows]) for k in ("delta_m","label_m"))
    coeff,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@coeff,y,rtol=0,atol=1e-12):
        raise ValueError("Incompatible labels")
    body=dict(schema="daedalus.terminal_icosahedral_adapter.v1",plan=PLAN,parent_sha256=parent_sha,
              source_teacher_sha256=teacher["content_sha256"],training_sha256=io.digest(rows),
              radius_m=radius,matrix=coeff.tolist(),facets=ConvexHull(x).equations.tolist())
    return rows,dict(body=body,sha256=io.digest(body))


def history(seq,donor,clip,bore,excluded,drawer,cable):
    gate=parent.gate
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    docs={k:io.pinned((k,v)) for k,v in face["sources"].items()}
    append=gate.prior.rack.ferrule.append_history
    bank=gate.prior.history(donor,trained,matched,face,docs,cable)
    bank=append(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for d in (drawer,clip) for t in d["trials"]])
    tools=[r["tool_m"] for r in excluded["rows"]]
    for goals in (seq["goals_m"],excluded["protocol"]["goals_m"],[g for r in bore["roster"] for g in r["goals_m"]]):
        bank=append(bank,[dict(goal_m=g,tool_m=t) for g in goals for t in tools])
    changed=io.pinned(station.sequence.RELEASE)
    for branch in seq["branches"]:
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(branch["section_mm"]))
        release=donor["release"] if branch["section_mm"]==donor["section_mm"] else changed["release"]
        point=forward_kinematics(arm,release["q_rad"]).tool_position().tolist()
        bank=append(bank,[dict(goal_m=seq["goals_m"][0],tool_m=point),dict(goal_m=seq["goals_m"][1],tool_m=branch["second"]["tool_m"])])
    return bank


def infer(model,baseline,tool,goal):
    body=model["body"]
    if io.digest(body)!=model["sha256"]:
        raise ValueError("Invalid model")
    if baseline["command_m"] is not None or baseline["status"]!="abstained":
        return baseline
    delta=np.subtract(goal,tool)
    facets=np.array(body["facets"])
    margin=float(max(facets[:,:3]@delta+facets[:,3]))
    issued=margin<=1e-12
    return dict(status="issued" if issued else "abstained",margin_m=margin,branch="icosahedral_linear" if issued else None,
                command_m=(tool+delta@body["matrix"]).tolist() if issued else None)


def audit():
    gate=parent.gate
    cable=io.pinned(gate.prior.CABLE)
    training,model=train(cable["model"]["sha256"])
    refs=(EVALUATION,station.SEQUENCE,source.NOMINAL,station.lessons.prior.parent.aspect.PRIOR,
          station.lessons.EVALUATION,station.lessons.prior.EXCLUDED,gate.DRAWER,source.parent.PREP)
    old,seq,donor,clip,bore,excluded,drawer,prep=map(io.pinned,refs)
    p=old["protocol"]
    bank=history(seq,donor,clip,bore,excluded,drawer,cable)
    if io.digest(bank)!=p["history_sha256"] or io.digest(p)!=old["protocol_sha256"] or model["body"]["parent_sha256"]!=p["policy_sha256"]:
        raise ValueError("Changed registry, held fixture or baseline")
    min_history_goal=min(math.dist(r["goal_m"],g) for r in training for g in bank[0])
    min_history_delta=min(math.dist(r["delta_m"],d) for r in training for d in bank[1])
    goal=p["goal_m"]
    spacing=min(math.dist(goal,r["goal_m"]) for r in training)
    eligible=(min_history_goal>=gate.prior.rack.TASK["min_historical_goal_m"] and min_history_delta>2e-12 and spacing>=.004)
    results=[]
    for branch,baseline,ident in zip(seq["branches"],old["results"],p["identities"],strict=True):
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(branch["section_mm"]))
        state=station.sequence.handoff(branch["second"]["run"],branch["second"]["assessment"])
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        old_dec=baseline["leg"]["decision"]
        if (geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or state!=baseline["handoff"]
                or tool!=baseline["leg"]["tool_m"] or baseline["leg"]["assessment"]["goal_m"]!=goal
                or old_dec["status"]!="abstained" or old_dec["command_m"] is not None):
            raise ValueError("Unmatched achieved request")
        delta_gap=min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in training)
        status="excluded_training"
        action=ik=forecast=run=None
        if eligible and delta_gap>=.004:
            action=infer(model,old_dec,tool,goal)
            status=action["status"]
            if action["command_m"] is not None:
                ik=bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    end=ik["retarget_q_rad"]
                    forecast=gate.predict(arm,state,end,dict(donor,identity=ident),32)
                    if forecast["allow"]:
                        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                        run=gate.dynamics.movement(arm,stock,state,end,goal,32,ident["inertia_kg_m2"],prep)
                    else:
                        status="forecast_withheld"
                else:
                    status="ik_failed"
        assessment=parent.replay.guide.mark(goal,status,forecast,run,dict(donor,release=state,identity=ident))
        results.append(dict(section_mm=branch["section_mm"],handoff_sha256=io.digest(state),baseline=old_dec,adapted=action,
                            delta_gap_m=delta_gap,ik=ik,forecast=forecast,assessment=assessment,run=run))
    return dict(schema="daedalus.terminal_block_icosahedron.v1",sources=dict([*refs,gate.prior.CABLE,station.sequence.RELEASE]),
                plan_sha256=io.digest(PLAN),training=training,model=model,history_goal_gap_m=min_history_goal,
                history_delta_gap_m=min_history_delta,held_goal_gap_m=spacing,evaluation_protocol_sha256=old["protocol_sha256"],
                results=results,scope="Synthetic ideal-controller labels; reused withheld terminal-block geometry after prior abstention. "
                                      "Training-only fit with no outcomes used. Native corrected demand gates unassessed for the changed wall.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
