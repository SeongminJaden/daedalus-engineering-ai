"""Fixed busbar pedestal point after the achieved dowel and ceramic sequence."""
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_ceramic_continuation as previous

seq,s,io=previous.seq,previous.s,previous.io
SOURCE=("embodiment-frame-ceramic-continuation-v1.json","ac2c2e891e97eca947504590996aa5627a6546362edc0643aad0963258ba1d14")
BASE_MM=(419,117,62)
GOAL=[BASE_MM[0]/1000,BASE_MM[1]/1000,(BASE_MM[2]+12)/1000]


def audit():
    prior,dowel,ceramic,old,loc,ck,donor,prep=map(io.pinned,(SOURCE,previous.PREFIX,seq.selection.CERAMIC,s.SEQUENCE,s.LOCATOR,
        seq.prior.static.MODEL,seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP))
    p=ceramic["registration"]
    if (prior["sources"].get(previous.PREFIX[0])!=previous.PREFIX[1] or prior["selection"]!=dowel["selection"] or
            prior["selection"]["body"]["selected"]!=24 or prior["model"]!=ck["model"]["sha256"] or
            prior["design"]!=donor["identity"] or prior["caps"]!=donor["caps"] or p["limits"]!=prep["limits"]
            or prior["payload_kg"]!=seq.selection.timing.loaded.MASS):
        raise ValueError("Changed design, clock, plant or model")
    arm=s.sim.source.transfer.wall.section_arm(s.sim.source.radial.bc._changed_forearm_length(s.sim.source.radial.bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if s.sim.source.transfer.wall.properties(arm)!=donor["properties"]:
        raise ValueError("Different plant")
    def tcp(state):
        return forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    def requests(doc,key):
        return [dict(goal_m=l["goal_m"],tool_m=tcp(w["start"])) for l in doc["legs"] for w in l[key].values()]
    hist,train,_,_=s.history.history()
    if io.digest(hist)!=loc["registration"]["history_sha256"]:
        raise ValueError("Changed historical bank")
    append=s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,requests(old,"executions"))
    hist=[sorted(set(hist[0])|{tuple(loc["registration"]["goal_m"])}),hist[1]]
    lessons,_=seq.prior.static.adapter.load(seq.prior.static.adapter.fmt.ROOT,seq.prior.static.adapter.TRAIN,"source_teacher_sha256")
    train=train+lessons
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Different training or history records")
    hist=append(hist,requests(dowel,"runs"))
    if io.digest(hist)!=prior["history_sha256"]:
        raise ValueError("Different predecessor history")
    hist=append(hist,[dict(goal_m=p["goal_m"],tool_m=tcp(st)) for st in [dowel["initial"],*[w["start"] for w in prior["runs"].values()]]])
    releases=previous.releases(dowel,donor)
    states={}
    for label,r in releases.items():
        d=prior["decisions"][label]
        if d["status"]!="passed":
            states[label]=None
            continue
        w=prior["runs"][d["execution"]]
        checks,end=seq.handoff(w["run"],r["state"],donor["identity"],donor["caps"])
        if not end or end!=w["end"] or checks!=w["checks"] or d["predecessors"]!=r["traces"]:
            raise ValueError("Unverified ceramic release")
        states[label]=end
    reg=dict(family="synthetic busbar pedestal height witness",frame="arm base",base_mm=BASE_MM,vertical_standoff_mm=12,
             goal_m=GOAL,history_sha256=io.digest(hist),training_sha256=io.digest(train),model=prior["model"],design=prior["design"],
             ticks=24,rates_hz=dowel["rates_hz"],caps=prior["caps"],limits=p["limits"],payload_kg=prior["payload_kg"],
             release_sha256={k:io.digest(v) if v else None for k,v in states.items()},min_historical_goal_m=.020,min_training_gap_m=.004)
    seal=io.digest(reg)
    fs=p["frame"]
    rot,off=seq.prior.static.adapter.frame(fs)
    stock=s.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    runs,decisions={},{}
    for label,state in states.items():
        gate=command=key=None
        status="blocked_predecessor"
        if state:
            tool=tcp(state)
            gate=s.admission(GOAL,tool,hist,train)
            gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["min_historical_goal_m"]
            status="geometry_excluded" if not gate["admitted"] else "abstained"
            if gate["admitted"]:
                command=seq.prior.static.adapter.predict(ck["model"],1000*(rot.T@(np.asarray(tool)-off)),
                    1000*(rot.T@(np.asarray(GOAL)-off)),fs)[label]
            if command is not None:
                key=io.digest([seal,state,command])
                if key not in runs:
                    ik=s.sim.source.radial.bc.solve_position(arm,command,state["q_rad"],.0001,[4.]*6,70,2700.)
                    run=checks=end=None
                    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                        run=seq.selection.timing.movement(arm,stock,state,ik["retarget_q_rad"],GOAL,24,donor["identity"]["inertia_kg_m2"],prep)
                        checks,end=seq.handoff(run,state,donor["identity"],donor["caps"])
                    runs[key]=dict(start=state,command_m=command,ik=ik,run=run,checks=checks,end=end)
                status="passed" if runs[key]["end"] is not None else "failed" if runs[key]["run"] else "ik_failed"
        decisions[label]=dict(status=status,gate=gate,command_m=command,execution=key)
    counterfactual=None
    if states["hull"] is not None and all(d["status"]=="geometry_excluded" for d in decisions.values()):
        # Static engineering diagnostic of the fixed point, not an issued action.
        seed=states["hull"]["q_rad"]
        counterfactual=[]
        for name,change in seq.prior.static.dowel.LENGTHS:
            geo=s.sim.source.transfer.wall
            bc=s.sim.source.radial.bc
            candidate=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),change),tuple(donor["section_mm"]))
            props=geo.properties(candidate)
            mass=donor["identity"]["mass_kg"]+(props["beam"]["mass_kg"]-donor["properties"]["beam"]["mass_kg"])
            ik=bc.solve_position(candidate,GOAL,seed,.0001,[4.]*6,70,2700.)
            result=None
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                measure=s.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(candidate)
                result=seq.prior.static.dowel.endpoint(candidate,props,measure,ik["retarget_q_rad"],GOAL,mass,donor)
            counterfactual.append(dict(length_case=name,seed_rad=seed,design_sha256=props["design_sha256"],mass_kg=mass,
                                       solver=ik,stationary_endpoint=result,policy_action=None,dynamic_result=None))
    return dict(schema="daedalus.frame_busbar_transfer.v1",sources=dict((SOURCE,previous.PREFIX,seq.selection.CERAMIC,s.SEQUENCE,s.LOCATOR,
                seq.prior.static.MODEL,seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP)),
                registration=reg,registration_sha256=seal,decisions=decisions,runs=runs,static_counterfactual=counterfactual,
                scope="One new authored base-frame point, fixed before inference, from a shared previously simulated prefix. "
                "Counterfactual static targets use prescribed common joint seed; nominal plant never achieved this release. The point represents a no-contact standoff only. No busbar CAD, electrical behavior, sensing or hardware tested.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
