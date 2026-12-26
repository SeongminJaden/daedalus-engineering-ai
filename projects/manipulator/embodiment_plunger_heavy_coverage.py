"""Evaluate the previously unqueried 3.66 mm cap-plunger policy cell at its own release."""
import math

from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_indicator_plunger_coverage as coverage

io, sim = cap.io, cap.sim


def audit():
    rows, control = coverage.evidence(coverage.choice.ROOT)
    p = control["protocol"]
    heavy = io.pinned(cap.previous.CONTROL)
    state = cap.verify_release(heavy)
    y = rows["3.66"]["outcome"]
    ident = heavy["identity"]
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    if (ident != y["actual_identity"] or geo.properties(arm)["design_sha256"] != ident["arm_sha256"]
            or tool != heavy["task"]["tool_m"] or io.digest(state) != y["release_sha256"]
            or any(heavy[k] != p[k] for k in ("caps","limits","payload_kg","rates_hz"))):
        raise ValueError("Unmatched 150 g release or plant")
    _, _, _, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    station,gate = cap.indicator.station,cap.parent.gate
    refs = (station.SEQUENCE, cap.source.NOMINAL, station.lessons.prior.parent.aspect.PRIOR,
            station.lessons.EVALUATION, station.lessons.prior.EXCLUDED, gate.DRAWER, gate.prior.CABLE,
            cap.indicator.previous.EVALUATION, cap.timing.choice.CONTROL,cap.NOMINAL,cap.LIGHT,cap.LOWER,
            cap.source.base.ADAPTER,cap.parent.replay.guide.dev.replay.ADAPTER,cap.indicator.MODEL)
    seq,donor,clip,bore,excluded,drawer,cable,old,plate,mid,light,lower,axial,diag,artifact = map(io.pinned,refs)
    hist = cap.indicator.previous.history(seq,donor,clip,bore,excluded,drawer,cable)
    append = gate.prior.rack.ferrule.append_history
    hist = append(hist,[dict(goal_m=r["goal_m"],tool_m=b["leg"]["tool_m"])
                        for b in old["results"] for r in old["protocol"]["roster"]])
    hist = append(hist,[dict(goal_m=r["goal_m"],tool_m=b["tool_m"])
                        for b in plate["branches"] for r in plate["protocol"]["roster"]] +
                       [dict(goal_m=heavy["target_m"],tool_m=r["tool_m"])
                        for r in (mid["result"],light["result"],lower["result"],heavy["task"])])
    if io.digest(hist) != p["history_sha256"] or artifact["model"]["sha256"] != p["model_sha256"]:
        raise ValueError("Changed historical bank or policy")
    goal = p["goal_m"]
    # Translating the start with fixed goal changes every training-request distance
    # by at most the Euclidean distance between the two starts.
    shift = math.dist(tool,control["tool_m"])
    gap_lower = control["training_delta_gap_m"] - shift
    try:
        sim.axis.edge.reject_overlap(goal,tool,hist)
        overlap = False
    except ValueError:
        overlap = True
    baseline = action = forecast = ik = run = None
    status = "excluded"
    if gap_lower >= .004 and control["spacing"]["eligible"] and not overlap:
        baseline = station.lessons.prior.parent.query(docs,trained,axial["model"],diag["model"],cable["model"],tool,goal)
        action = cap.indicator.previous.infer(artifact["model"],baseline,tool,goal)
        status = action["status"]
        if action["command_m"] is not None:
            ik = bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            status = "ik_failed"
            if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                end = ik["retarget_q_rad"]
                forecast = cap.timing.forecast(arm,state,end,ident,p["caps"],p["limits"],p["payload_kg"],p["ticks"])
                status = "forecast_withheld"
                if forecast["allow"]:
                    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                    run = cap.loaded.movement(arm,arm,stock,state,end,goal,p["ticks"],ident["inertia_kg_m2"],
                                              io.pinned(cap.source.parent.PREP),mass=p["payload_kg"])
                    status = action["status"]
    assessment = cap.parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
    qualified = assessment["passed"] if run is not None else False if status=="abstained" else None
    prior_pass = y["original_gates"] and all(y["metrics"][k]<=v for k,v in coverage.choice.CAPS.items()) and y["metrics"]["task_s"]<=2.
    return dict(schema="daedalus.plunger_heavy_coverage.v1",sources=dict([coverage.DATA,coverage.PLUNGER,cap.previous.CONTROL,*refs]),
                protocol_sha256=control["protocol_sha256"],goal_m=goal,ticks=p["ticks"],payload_kg=p["payload_kg"],
                identity=ident,model_sha256=p["model_sha256"],release_sha256=io.digest(state),tool_m=tool,
                start_shift_m=shift,training_delta_gap_lower_m=gap_lower,historical_overlap=overlap,
                baseline=baseline,action=action,status=status,ik=ik,forecast=forecast,run=run,assessment=assessment,
                indicator_pass=prior_pass,coverage_lower=int(prior_pass)+int(qualified is True),
                coverage_upper=int(prior_pass)+int(qualified is not False),
                scope="Reused task; matched deadline, design-specific achieved release. The 48-tick indicator and 64-tick plunger are separate requests.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
