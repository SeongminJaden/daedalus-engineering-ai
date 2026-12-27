"""One authored locator-fork datum after the achieved 72-tick micrometer release."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_micrometer_intermediate_clock as clock

strip=clock.prior.strip
io=strip.io
SOURCE=("embodiment-micrometer-intermediate-clock-v1.json","481f92b449b8c0dec3d5ea6afdcc04fd0d9b65d0491747a586bd1983b3408406")
GRATING=("embodiment-grating-holder-transfer-v1.json","628ddc73a5e4d70eb7c1c8bf9e42a0f5c17f9d26c14163607a4fc85925217f0a")
# Base-frame locator fork. Witness is 15 mm forward of the web, at tine midspan.
WEB_MM=(390,248,137)
GOAL=[(WEB_MM[0]+15)/1000,WEB_MM[1]/1000,WEB_MM[2]/1000]


def history():
    initial,hist,train,refs=strip.strata.lattice.geometry_inputs()
    src,rev,mid,levels,fwd,micro,grating=map(io.pinned,(strip.SOURCE,strip.prior.bridge.REVERSE,strip.MID,
        strip.prior.bridge.reverse.forward.choice.STRATA,strip.prior.bridge.reverse.FORWARD,clock.prior.selection.NEXT,GRATING))
    append=strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    g=rev["protocol"]["goals_m"]
    extra=[dict(goal_m=x,tool_m=t) for x in [*g,levels["cases"]["45"]["registration"]["body"]["selected_goal_m"]] for _,t,_,_ in initial]
    extra.extend(dict(goal_m=x,tool_m=r["tool_m"]) for r in rev["rows"] for x in (g[1],mid["protocol"]["midpoint_m"]))
    extra.extend(dict(goal_m=g[0],tool_m=b["tool_m"]) for r in fwd["rows"] for b in r["branches"].values() if "tool_m" in b)
    extra.extend(dict(goal_m=r["goal_m"],tool_m=[v/1000 for v in src["protocol"]["offline_test"]["origin_mm"]]) for r in src["offline"])
    hist=append(hist,extra)
    if io.digest(hist)!=micro["protocol"]["history_sha256"] or io.digest(train)!=micro["protocol"]["training_sha256"]:
        raise ValueError("Changed micrometer exclusion bank")
    for doc in (micro,grating["target"]):
        if io.digest(hist)!=doc["protocol"]["history_sha256"]:
            raise ValueError("Changed later exclusion bank")
        if doc["protocol"]["starts"] != micro["protocol"]["starts"]:
            raise ValueError("Different historical fixture releases")
        hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in doc["protocol"]["candidates"] for r in micro["rows"]])
    return hist,train,src["model"],refs


def audit():
    base=io.pinned(SOURCE)
    hist,train,model,refs=history()
    prev=base["run"]
    if (base["reserve_pass"] is not True or not all(prev["checks"].values()) or io.digest(prev["trace"])!=prev["trace_sha256"]
            or base["model"]!=model["sha256"] or base["ticks"]!=72):
        raise ValueError("Missing qualified micrometer predecessor")
    state={k:prev["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    ident=base["start"]["identity"]
    bc,wall=cap.sim.source.radial.bc,cap.sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.61))
    if wall.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
        raise ValueError("Arm mismatch")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    rack=strip.relay.cap.parent.gate.prior.rack
    spacing,=rack.separation([GOAL],hist,train)
    actual_lessons=sum((io.pinned(ref)["training"] for ref in (strip.prior.lessons.ICO,strip.prior.lessons.SHELL)),[])
    if io.digest(actual_lessons)!=model["body"]["training_sha256"]:
        raise ValueError("Changed adapter training records")
    delta=[g-t for g,t in zip(GOAL,tool)]
    gaps=[min(math.dist(delta,r["delta_m"]) for r in records) for records in (train,actual_lessons)]
    center,radius=strip.relay.socket._reach_sphere(arm)
    checks=dict(historical_goal=spacing["historical_gap_m"]>=rack.TASK["min_historical_goal_m"],
                training_goal=spacing["train_gap_m"]>=rack.dev.replay.policy.SPACING,
                training_displacement=min(gaps)>=.004,reach=math.dist(GOAL,center)<=radius,
                joint_limits=arm.within_limits(state["q_rad"],tol=0),history_request=True)
    try:
        strip.relay.sim.axis.edge.reject_overlap(GOAL,tool,hist)
    except ValueError:
        checks["history_request"]=False
    micro=io.pinned(clock.prior.selection.NEXT)["protocol"]
    reg=dict(family="synthetic locator fork tine witness",web_mm=WEB_MM,goal_m=GOAL,ticks=72,rates_hz=micro["rates_hz"],
             predecessor=prev["trace_sha256"],start=dict(identity=ident,release_sha256=io.digest(state)),model=base["model"],
             caps=base["caps"],native_caps=micro["caps"],limits=micro["limits"],payload_kg=micro["payload_kg"],
             history_sha256=io.digest(hist),training_sha256=io.digest(train),lesson_sha256=io.digest(actual_lessons),
             geometry_sources=refs,checks=checks,spacing=spacing,training_delta_gaps_m=gaps)
    seal=io.digest(reg)
    status="geometry_excluded"
    action=ik=pred=run=passed=None
    if all(checks.values()):
        _,_,query,_,_,donor,prep=strip.relay.socket.previous.registry()
        parent=io.pinned(strip.strata.lattice.ADAPTER)["model"]
        if model["body"]["parent_sha256"]!=parent["sha256"]:
            raise ValueError("Wrong parent model")
        action=strip.prior.infer(model,cap.indicator.previous.infer(parent,query(tool,GOAL),tool,GOAL),tool,GOAL)
        status=action["status"]
        if action["command_m"] is not None:
            ik=bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            status="ik_failed"
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                end=ik["retarget_q_rad"]
                pred=clock.forecast(arm,state,end,ident,micro,72)
                status="forecast_withheld"
                if pred["allow"]:
                    stock=cap.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                    run=cap.loaded.movement(arm,arm,stock,state,end,GOAL,72,ident["inertia_kg_m2"],prep,mass=micro["payload_kg"])
                    native=cap.parent.replay.guide.mark(GOAL,action["status"],pred,run,dict(donor,identity=ident,release=state))
                    passed=native["passed"] and all(run["checks"].values()) and run["stress_pa"]<=base["caps"]["stress_pa"] and run["peak_requested_nm"]<=base["caps"]["torque_nm"]
                    status="passed" if passed else "failed"
    return dict(schema="daedalus.locator_fork_transfer.v1",sources=dict((SOURCE,GRATING,clock.prior.selection.NEXT,strip.SOURCE,strip.strata.lattice.ADAPTER)),
                registration=reg,registration_sha256=seal,status=status,action=action,ik=ik,forecast=pred,run=run,passed=passed,
                scope="One separately authored no-contact fixture point. Sealed from a reused simulated predecessor, "
                "not independent commissioning. No replacement, design selection, refitting or hardware test.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
