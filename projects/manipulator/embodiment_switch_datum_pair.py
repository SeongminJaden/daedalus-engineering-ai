"""Prospective single-datum comparison from two archived 150 g commissioning releases."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_plunger_heavy_coverage as heavy

io,sim = cap.io,cap.sim
GOAL_MM = (410,209,52)
HEAVY = ("embodiment-plunger-heavy-coverage-v1.json","0c1ab03efcb5c87af7b38608e5021131f602f645ef0a1cf6000face1c0b811a0")
CURRICULUM = ("embodiment-cap-plunger-curriculum-v1.json","caa63c9eca17fb06b9a3f25fcf5ce305f64eb312cfdfba0dc5abb30015574b62")


def registry():
    control = io.pinned(heavy.coverage.PLUNGER)
    p = control["protocol"]
    by_name = {k:io.pinned((k,v)) for k,v in p["sources"].items()}
    station,gate = cap.indicator.station,cap.parent.gate
    def get(ref):
        if p["sources"][ref[0]] != ref[1]:
            raise ValueError("Source mismatch")
        return by_name[ref[0]]
    seq,donor,clip,bore,excluded,drawer,cable = map(get,(station.SEQUENCE,cap.source.NOMINAL,
        station.lessons.prior.parent.aspect.PRIOR,station.lessons.EVALUATION,station.lessons.prior.EXCLUDED,
        gate.DRAWER,gate.prior.CABLE))
    hist = cap.indicator.previous.history(seq,donor,clip,bore,excluded,drawer,cable)
    append = gate.prior.rack.ferrule.append_history
    old = get(cap.indicator.previous.EVALUATION)
    hist = append(hist,[dict(goal_m=r["goal_m"],tool_m=b["leg"]["tool_m"])
                        for b in old["results"] for r in old["protocol"]["roster"]])
    plate = get(cap.timing.choice.CONTROL)
    nominal,light,lower,thick = map(get,(cap.NOMINAL,cap.LIGHT,cap.LOWER,cap.previous.CONTROL))
    hist = append(hist,[dict(goal_m=r["goal_m"],tool_m=b["tool_m"])
                        for b in plate["branches"] for r in plate["protocol"]["roster"]]+
                       [dict(goal_m=thick["target_m"],tool_m=r["tool_m"])
                        for r in (nominal["result"],light["result"],lower["result"],thick["task"])])
    _,_,_,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    axial,diag,cal,rotated,artifact = map(get,(cap.source.base.ADAPTER,cap.parent.replay.guide.dev.replay.ADAPTER,
        station.lessons.prior.parent.CALIBRATION,station.LESSONS,cap.indicator.MODEL))
    train = (trained["train_rows"]+axial["model"]["body"]["synthetic_equivalents"]+diag["model"]["body"]["added"]
             +cable["training_rows"]+cal["training"]+clip["training"]+rotated["training"]+artifact["training"])
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Changed historical exclusion bank")
    comparator = io.pinned(HEAVY)
    hist = append(hist,[dict(goal_m=p["goal_m"],tool_m=t) for t in (control["tool_m"],comparator["tool_m"])])
    train = train + io.pinned(CURRICULUM)["training"]
    def query(tool,goal):
        base = station.lessons.prior.parent.query(docs,trained,axial["model"],diag["model"],cable["model"],tool,goal)
        return cap.indicator.previous.infer(artifact["model"],base,tool,goal)
    return hist,train,query,((3.60,nominal),(3.66,thick)),p,donor,get(cap.source.parent.PREP)


def audit():
    hist,train,query,roster,p,donor,prep = registry()
    goal = [x/1000 for x in GOAL_MM]
    protocol = dict(family="switch datum inspection",goal_m=goal,frame="arm base",ticks=64,payload_kg=.150,
                    objective="Minimum mass among full gated passes at the fixed deadline.",caps=p["caps"],limits=p["limits"],
                    model_sha256=p["model_sha256"],history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),
                    sources=dict([heavy.coverage.PLUNGER,HEAVY,CURRICULUM,*p["sources"].items()]),
                    starts=[dict(identity=d["identity"],release_sha256=io.digest(cap.verify_release(d))) for _,d in roster])
    seal = io.digest(protocol)
    spacing, = cap.parent.gate.prior.rack.separation([goal],hist,train)
    rows = []
    for wall,d in roster:
        bc,geo = sim.source.radial.bc,sim.source.transfer.wall
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,wall))
        ident,state = d["identity"],d["release"]
        if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
            raise ValueError("Mismatched geometry")
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        gap = min(math.dist([g-t for g,t in zip(goal,tool)],r["delta_m"]) for r in train)
        try:
            sim.axis.edge.reject_overlap(goal,tool,hist)
            overlap=False
        except ValueError:
            overlap=True
        status="excluded"
        action=ik=forecast=run=None
        if spacing["eligible"] and gap>=.004 and not overlap:
            action=query(tool,goal)
            status=action["status"]
            if action["command_m"] is not None:
                ik=bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                status="ik_failed"
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    end=ik["retarget_q_rad"]
                    forecast=cap.timing.forecast(arm,state,end,ident,p["caps"],p["limits"],.150,64)
                    status="forecast_withheld"
                    if forecast["allow"]:
                        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                        run=cap.loaded.movement(arm,arm,stock,state,end,goal,64,ident["inertia_kg_m2"],prep,mass=.150)
                        if any(run["trace"][0][k]!=v for k,v in state.items()):
                            raise ValueError("Wrong achieved release")
                        status=action["status"]
        assessment=cap.parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
        rows.append(dict(wall_mm=wall,identity=ident,release_sha256=io.digest(state),tool_m=tool,training_request_gap_m=gap,
                         overlap=overlap,status=status,action=action,ik=ik,forecast=forecast,run=run,assessment=assessment))
    eligible=[r for r in rows if r["assessment"]["passed"] is True]
    winner=min(eligible,key=lambda r:r["identity"]["mass_kg"])["wall_mm"] if eligible else None
    return dict(schema="daedalus.switch_datum_pair.v1",protocol=protocol,protocol_sha256=seal,
                spacing=spacing,rows=rows,selected_wall_mm=winner)


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
