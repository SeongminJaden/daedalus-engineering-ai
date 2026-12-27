"""One fixed pan reset contrast, replacing the post-carton state with its own commissioning release."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_weigh_pan as pan
from . import embodiment_frame_carton_pan_choice as selector

CHOICE=("embodiment-frame-carton-pan-choice-v1.json","a5ef130a495db921589e57c71573d43b8926957b787f4d3b0568f0992a5ddef4")
seq,io = pan.seq,pan.io


def admission(goal,tool,hist,train,old_tool):
    # The original registered goal remains fixed; include its old displacement in the request bank.
    compared=[hist[0],list(hist[1])+[tuple(np.subtract(goal,old_tool))]]
    gate=pan.fixture.prior.s.admission(goal,tool,compared,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
    return gate


def report():
    refs=(CHOICE,selector.PAN,pan.prior.ADAPTED,pan.prior.curriculum.audit.CARTON,pan.prior.curriculum.audit.MODEL,
          seq.prior.static.FIXTURE,seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP)
    choice,old,adapted,carton,frozen,record,donor,prep=map(io.pinned,refs)
    p=old["registration"]
    winning,=(d for d in choice["decisions"] if d["deadlines_s"]==dict(carton=1.25,pan=1.))
    if (winning["selected"]!=["short","adapted"] or choice["evidence"]["source"]!=dict([selector.PAN])
            or io.digest(p)!=old["registration_sha256"] or p["design"]!=donor["identity"]
            or p["caps"]!=donor["caps"] or p["limits"]!=prep["limits"]
            or p["payload_kg"]!=seq.selection.timing.loaded.MASS or p["ticks"]!=32 or p["rates_hz"]!=[32,256]):
        raise ValueError("Unmatched selection, control or plant")
    state=seq.prior.replay.check_release(record,donor)
    if io.digest(state)==p["start_sha256"]:
        raise ValueError("Reset contrast requires different states")
    src=seq.prior.static.dowel
    geo,bc=src.sim.source.transfer.wall,src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"]:
        raise ValueError("Different short geometry")
    hist,train=pan.banks(arm,carton,adapted["training_rows"])
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Different exclusion banks")
    goal=p["geometry"]["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    reg=dict(sources=dict(refs),contrast="direct from archived commissioning vs achieved post-carton",
             training_sha256=p["training_sha256"],history_sha256=p["history_sha256"],goal_m=goal,
             commissioning_hold_trace=donor["commissioning"]["hold"]["trace_sha256"],start_sha256=io.digest(state),
             old_start_sha256=p["start_sha256"],checkpoint=adapted["model"]["sha256"],baseline=frozen["model"]["sha256"],
             ticks=32,rates_hz=p["rates_hz"],caps=p["caps"],payload_kg=p["payload_kg"],
             eligibility="original registration bank plus previously evaluated pan displacement; exact goal reused by design",
             budget="single adapted radial execution; share exact frozen command only")
    seal=io.digest(reg)
    gate=admission(goal,tool,hist,train,old["tool_m"])
    methods={name:dict(status="geometry_excluded",command_m=None,execution=None) for name in ("frozen","adapted")}
    ik=static=run=checks=None
    if gate["admitted"]:
        frame=frozen["evaluation_frame"]
        rot,offset=pan.prior.curriculum.adapter.frame(frame)
        def local(point):
            return 1000*(rot.T@(np.asarray(point)-offset))
        for name,model in (("adapted",adapted["model"]),("frozen",frozen["model"])):
            cmd=pan.prior.curriculum.adapter.predict(model,local(tool),local(goal),frame)["radial"]
            methods[name].update(command_m=cmd,status="abstained" if cmd is None else "issued_unexecuted")
        cmd=methods["adapted"]["command_m"]
        if cmd is not None:
            ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
            status="ik_failed"
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                static=src.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,donor["identity"]["mass_kg"],donor)
                status="static_fail"
                if static["eligible"]:
                    run=seq.selection.timing.movement(arm,stock,state,ik["retarget_q_rad"],goal,32,
                                                      donor["identity"]["inertia_kg_m2"],prep)
                    if io.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=v for k,v in state.items()):
                        raise ValueError("Invalid achieved state continuity")
                    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
                    checks.update(mass=static["checks"]["mass"],stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"],
                                  torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"])
                    if set(checks)!=selector.GATES:
                        raise ValueError("Changed physical gates")
                    status="passed" if all(checks.values()) else "failed"
            for m in methods.values():
                if m["command_m"]==cmd:
                    m.update(status=status,execution=run["trace_sha256"] if run else None)
    return dict(schema="daedalus.frame_pan_release_transfer.v1",registration=reg,registration_sha256=seal,
                tool_m=tool,tool_displacement_from_control_m=math.dist(tool,old["tool_m"]),gate=gate,decisions=methods,
                ik=ik,static=static,run=run,checks=checks,post_carton_control=dict(checks=old["checks"],
                    trace_sha256=old["run"]["trace_sha256"],error_m=old["run"]["trace"][-1]["error_m"]),
                scope="Same previously observed pan goal. One achieved original commissioning state, no fresh commissioning. "
                      "A direct approach tests a different task start, not completion of the two-task route.")


if __name__=="__main__":
    import json
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
