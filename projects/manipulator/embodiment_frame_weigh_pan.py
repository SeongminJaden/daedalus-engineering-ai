"""One preregistered, synthetic weigh-pan center witness from the achieved carton end."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_carton_settle as settle

prior = settle.timing.prior
fixture = prior.curriculum.fixture
seq, io = prior.seq, prior.io
SETTLED = ("embodiment-frame-carton-settle-v1.json","8dbe90be10cf0077159bb72ae277fffa689aa1a1dc2046c86aa5adbd810c58f6")
# Base-frame location of the center of the scale foot, level pan and vertical sensing clearance.
FOOT_MM = (390,265,85)
PAN_HEIGHT_MM, CLEARANCE_MM = 35,10


def geometry():
    x,y,z = FOOT_MM
    return dict(family="synthetic weigh pan center standoff",foot_mm=FOOT_MM,
                pan_height_mm=PAN_HEIGHT_MM,clearance_mm=CLEARANCE_MM,
                goal_m=[x/1000,y/1000,(z+PAN_HEIGHT_MM+CLEARANCE_MM)/1000])


def banks(arm,carton,additions):
    s = fixture.prior.s
    history,train,_,_ = s.history.history()
    add = s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    def tcp(state):
        return forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    def requests(doc,key):
        return [dict(tool_m=tcp(w["start"]),goal_m=l["goal_m"]) for l in doc["legs"] for w in l[key].values()]
    refs=carton["registration"]["sources"]
    def load(ref):
        if refs.get(ref[0])!=ref[1]:
            raise ValueError("Different carton history lineage")
        return io.pinned(ref)
    history=add(history,requests(load(s.SEQUENCE),"executions"))
    history=[sorted(set(history[0])|{tuple(load(s.LOCATOR)["registration"]["goal_m"])}),history[1]]
    prefix=load(fixture.prior.previous.PREFIX)
    ceramic=load(fixture.prior.SOURCE)
    w,=ceramic["runs"].values()
    history=add(history,requests(prefix,"runs"))
    history=add(history,[dict(goal_m=ceramic["goal_m"],tool_m=tcp(st)) for st in (prefix["initial"],w["start"])])
    history=add(history,[dict(goal_m=load(fixture.BUSBAR)["registration"]["goal_m"],tool_m=tcp(w["end"]))])
    adapter=prior.curriculum.adapter
    observed,_=adapter.load(adapter.fmt.ROOT,adapter.TEST,"teacher_sha256")
    history=add(history,observed)
    lessons,_=adapter.load(adapter.fmt.ROOT,adapter.TRAIN,"source_teacher_sha256")
    train=train+lessons
    if (io.digest(history)!=carton["registration"]["history_sha256"]
            or io.digest(train)!=carton["registration"]["training_sha256"]):
        raise ValueError("Unverified carton exclusion bank")
    previous_goal=carton["registration"]["geometry"]["goal_m"]
    return add(history,[dict(goal_m=previous_goal,tool_m=r["tool_m"]) for r in carton["rows"].values()]),train+additions


def report():
    curriculum=prior.curriculum
    src=seq.prior.static.dowel
    refs=(SETTLED,settle.SOURCE,prior.ADAPTED,curriculum.audit.CARTON,curriculum.audit.MODEL,
          seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP)
    held,move,adapted,carton,frozen,donor,prep=map(io.pinned,refs)
    state=held["qualified_end"]
    if (not state or held["aggregate"]!=settle.assess(held["hold_run"],held["hold_start"],move)
            or not held["aggregate"]["passed"] or any(v!=held["hold_run"]["trace"][-1][k] for k,v in state.items())
            or held["sources"].get(settle.SOURCE[0])!=settle.SOURCE[1] or
            adapted["model"]["body"]["extra_training_sha256"]!=io.digest(adapted["training_rows"]) or
            adapted["model"]["body"]["parent_sha256"]!=frozen["model"]["sha256"]):
        raise ValueError("Different predecessor or model")
    bc,geo=src.sim.source.radial.bc,src.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"] or prep["limits"]!=donor["limits"] or donor["payload_kg"]!=seq.selection.timing.loaded.MASS:
        raise ValueError("Unmatched plant")
    hist,train=banks(arm,carton,adapted["training_rows"])
    reg=dict(geometry=geometry(),sources=dict(refs),start_sha256=io.digest(state),design=donor["identity"],
             historical_goal_min_m=.020,training_min_m=.004,history_sha256=io.digest(hist),training_sha256=io.digest(train),
             methods=["frozen_radial","adapted_radial"],ticks=32,rates_hz=[32,256],caps=donor["caps"],
             limits=prep["limits"],payload_kg=donor["payload_kg"],physical_budget="adapted radial only; share identical baseline action")
    seal=io.digest(reg)
    goal=reg["geometry"]["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    gate=fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["historical_goal_min_m"]
    decisions={k:dict(status="excluded",command_m=None,static_endpoint=None,execution=None) for k in reg["methods"]}
    run=checks=None
    if gate["admitted"]:
        adapter=curriculum.adapter
        frame=frozen["evaluation_frame"]
        rot,off=adapter.frame(frame)
        local=lambda p:1000*(rot.T@(np.asarray(p)-off))
        stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        results={}
        for k,model in zip(reg["methods"],[frozen["model"],adapted["model"]],strict=True):
            cmd=adapter.predict(model,local(tool),local(goal),frame)["radial"]
            d=decisions[k]
            d.update(status="abstained",command_m=cmd)
            if cmd is None:
                continue
            key=io.digest(cmd)
            if key not in results:
                ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
                ep=None
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    ep=src.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,donor["identity"]["mass_kg"],donor)
                results[key]=ep
            ep=results[key]
            d.update(status="ik_failed" if ep is None else "static_pass" if ep["eligible"] else "static_fail",static_endpoint=ep)
        chosen=decisions["adapted_radial"]
        if chosen["status"]=="static_pass":
            run=seq.selection.timing.movement(arm,stock,state,chosen["static_endpoint"]["q_rad"],goal,32,
                                              donor["identity"]["inertia_kg_m2"],prep)
            if io.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=v for k,v in state.items()):
                raise ValueError("Broken achieved state transfer")
            checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
            checks.update(mass=donor["identity"]["mass_kg"]<=reg["caps"]["mass_kg"],
                          torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                          stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
            for d in decisions.values():
                if d["command_m"]==chosen["command_m"]:
                    d.update(status="passed" if all(checks.values()) else "failed",execution=run["trace_sha256"])
    return dict(schema="daedalus.frame_weigh_pan.v1",registration=reg,registration_sha256=seal,tool_m=tool,
                gate=gate,decisions=decisions,run=run,checks=checks,scope="One authored weigh-pan point, fixed before inference. "
                "Shared synthetic plant, policy and achieved carton prefix. No scale contact, weight reading or hardware test.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
