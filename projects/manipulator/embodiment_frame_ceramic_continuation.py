"""Query the registered ceramic mark from the achieved 24+24 dowel endpoint."""
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_selected_sequence as seq

s=seq.selection.source
io=seq.io
PREFIX=("embodiment-frame-selected-sequence-v1.json","04f381fa2fec98ed5ef66dc56bfe8f58c60472b154d5aaa6c1316841b9db2b6f")


def releases(d,donor):
    out={}
    for label in ("hull","radial"):
        state=d["initial"]
        hashes=[]
        for leg in d["legs"]:
            decision=leg["decisions"][label]
            if state is None or decision["status"]!="passed":
                state=None
                continue
            w=leg["runs"][decision["execution"]]
            checks,end=seq.handoff(w["run"],state,donor["identity"],donor["caps"])
            if end is None or w["start"]!=state or w["end"]!=end or w["checks"]!=checks:
                raise ValueError("Invalid achieved predecessor")
            state=end
            hashes.append(w["run"]["trace_sha256"])
        out[label]=dict(state=state,traces=hashes)
    return out


def audit():
    prefix,choice,ceramic,old,donor,ck,prep,locator=map(io.pinned,(PREFIX,seq.CHOICE,seq.selection.CERAMIC,s.SEQUENCE,
        seq.prior.replay.source.NOMINAL,seq.prior.static.MODEL,seq.prior.replay.source.parent.PREP,s.LOCATOR))
    p=ceramic["registration"]
    if (io.digest(p)!=ceramic["registration_sha256"] or prefix["selection"]!=choice["decision"]
            or prefix["selection"]["body"]["selected"]!=24 or prefix["ticks"]!=[24,24] or len(prefix["legs"])!=2
            or prefix["model"]!=p["checkpoint"] or prefix["model"]!=ck["model"]["sha256"] or prefix["initial"]!=donor["release"]
            or prefix["caps"]!=p["caps"] or prefix["design"]!=p["selected_design"] or prefix["design"]!=donor["identity"]
            or p["limits"]!=prep["limits"] or p["payload_kg"]!=seq.selection.timing.loaded.MASS or p["goal_m"]!=s.GOAL):
        raise ValueError("Different selection, fixture or plant")
    states=releases(prefix,donor)
    bc,wall=s.sim.source.radial.bc,s.sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if wall.properties(arm)!=donor["properties"]:
        raise ValueError("Changed physical arm")
    hist,train,_,_=s.history.history()
    if io.digest(hist)!=locator["registration"]["history_sha256"]:
        raise ValueError("Different historical bank")
    def requests(doc,key):
        return [dict(goal_m=leg["goal_m"],tool_m=forward_kinematics(arm,w["start"]["q_rad"]).tool_position().tolist())
                for leg in doc["legs"] for w in leg[key].values()]
    append=s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,requests(old,"executions"))
    hist=[sorted(set(hist[0])|{tuple(locator["registration"]["goal_m"])}),hist[1]]
    lessons,_=seq.prior.static.adapter.load(seq.prior.static.adapter.fmt.ROOT,seq.prior.static.adapter.TRAIN,"source_teacher_sha256")
    train=train+lessons
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Different target registration exclusions")
    hist=append(hist,requests(prefix,"runs"))
    goal=p["goal_m"]
    fs=p["frame"]
    rot,off=seq.prior.static.adapter.frame(fs)
    stock=s.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    decisions,runs={},{}
    for label,release in states.items():
        state=release["state"]
        status="blocked_predecessor"
        gate=cmd=key=None
        if state is not None:
            tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            gate=s.admission(goal,tool,hist,train)
            status="excluded" if not gate["admitted"] else "abstained"
            if gate["admitted"]:
                cmd=seq.prior.static.adapter.predict(ck["model"],1000*(rot.T@(np.asarray(tool)-off)),
                        1000*(rot.T@(np.asarray(goal)-off)),fs)[label]
            if cmd is not None:
                key=io.digest([state,goal,cmd])
                if key not in runs:
                    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
                    run=checks=end=None
                    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                        run=seq.selection.timing.movement(arm,stock,state,ik["retarget_q_rad"],goal,24,donor["identity"]["inertia_kg_m2"],prep)
                        checks,end=seq.handoff(run,state,donor["identity"],donor["caps"])
                    runs[key]=dict(start=state,command_m=cmd,ik=ik,run=run,checks=checks,end=end)
                status="passed" if runs[key]["end"] is not None else "failed" if runs[key]["run"] else "ik_failed"
        decisions[label]=dict(status=status,command_m=cmd,admission=gate,execution=key,predecessors=release["traces"])
    return dict(schema="daedalus.frame_ceramic_continuation.v1",sources=dict((PREFIX,seq.CHOICE,seq.selection.CERAMIC,s.SEQUENCE,
                seq.prior.replay.source.NOMINAL,seq.prior.static.MODEL,seq.prior.replay.source.parent.PREP,s.LOCATOR)),
                selection=prefix["selection"],ceramic_registration=ceramic["registration_sha256"],goal_m=goal,
                design=donor["identity"],model=prefix["model"],history_sha256=io.digest(hist),payload_kg=p["payload_kg"],
                caps=donor["caps"],ticks=[24,24,24],decisions=decisions,runs=runs,commissioned_start_control=choice["transfer_selected"],
                scope="New achieved-state transition onto the previously observed ceramic fixture. Prefix traces reused exactly. "
                "Development-selected clock, no additional fitting, tuning, reset or replacement. No hardware or contact assessment.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
