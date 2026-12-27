"""Fit an anchored isotropic displacement law on authenticated synthetic lessons."""
import math
import numpy as np
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_lattice_midpoint_bridge as bridge
from . import embodiment_combined_lesson_adapter as lessons

io, relay, strata = bridge.io, bridge.relay, bridge.strata
TEST = dict(origin_mm=[325,-185,235],direction=[2,-3,4],depths_mm=[70,100],family="oblique_depth_gauge")


def fit(ico,shell):
    parent = lessons.fit(ico,shell)
    rows = ico["training"] + shell["training"]
    x,y = (np.asarray([r[k] for r in rows]) for k in ("delta_m","label_m"))
    gain = float(np.sum(x*y)/np.sum(x*x))
    if not math.isfinite(gain) or not np.allclose(x*gain,y,atol=1e-12,rtol=0):
        raise ValueError("Teaching displacements contradict isotropic gain")
    body = dict(schema="daedalus.anchored_isotropic_translation.v1",gain=gain,
                max_radius_m=float(np.linalg.norm(x,axis=1).max()),parent_sha256=parent["sha256"],
                teacher_sha256=parent["body"]["teacher_sha256"],training_sha256=io.digest(rows),
                sources=dict((lessons.ICO,lessons.SHELL)),count=len(rows),
                support_assumption="SO(3) equivariance and linear scaling to zero within demonstrated radius")
    return dict(body=body,sha256=io.digest(body))


def infer(model,base,tool,goal):
    b = model["body"]
    if io.digest(b) != model["sha256"]:
        raise ValueError("Changed isotropic fit")
    if base["status"] != "abstained" or base["command_m"] is not None:
        return base
    delta = np.subtract(goal,tool)
    excess = float(np.linalg.norm(delta))-b["max_radius_m"]
    if not math.isfinite(excess):
        raise ValueError("Nonfinite request")
    if excess > 1e-12:
        return dict(status="abstained",branch=None,command_m=None,margin_m=excess)
    return dict(status="issued",branch="anchored_isotropic_fit",command_m=(np.asarray(tool)+b["gain"]*delta).tolist(),margin_m=excess)


def audit():
    model = fit(*map(io.pinned,(lessons.ICO,lessons.SHELL)))
    lattice,prior,combined = map(io.pinned,(strata.CONTROL,bridge.REVERSE,strata.lattice.ADAPTER))
    if model["body"]["parent_sha256"] != combined["model"]["sha256"]:
        raise ValueError("Wrong baseline checkpoint")
    starts,hist,train,_ = strata.lattice.geometry_inputs()
    _,_,query,_,_,donor,prep = relay.socket.previous.registry()
    reg = lattice["registration"]
    goal = prior["protocol"]["goals_m"][1]
    protocol = dict(sources=dict((strata.CONTROL,bridge.REVERSE,strata.lattice.ADAPTER)),model_sha256=model["sha256"],
                    offline_test=TEST,route_goal_m=goal,rates_hz=reg["body"]["rates_hz"],ticks=64,
                    route_split="reused development",offline_split="predeclared independent command-only synthetic family")
    seal = io.digest(protocol)
    rows = []
    route_history = []
    for r,s,initial in zip(prior["rows"],lattice["rows"],starts,strict=True):
        start,trace = bridge.verified_start(r,s,reg,initial)
        _,tool,state,ident = start
        source = dict(identity=ident,release_sha256=io.digest(state))
        base = cap.indicator.previous.infer(combined["model"],query(tool,goal),tool,goal)
        archived = r["successor"]["policies"]["combined"]["action"]
        if (not r["eligible"] or r["training_delta_gap_m"] < .004 or base != archived
                or base["status"] != "abstained"):
            raise ValueError("Missing matched baseline or changed exclusions")
        body = dict(reg["body"],starts=[source],selected_goal_m=goal,candidates=[dict(goal_m=goal,eligible=True)],
                    model_sha256=model["sha256"],sequence_sha256=seal,predecessor_trace_sha256=trace)
        result, = relay.socket.execute(dict(body=body,sha256=io.digest(body)),[start],
                                       lambda t,g: infer(model,base,t,g),donor,prep)
        rows.append(dict(start=source,predecessor_trace_sha256=trace,registration=body,baseline=base,adapted=result))
        route_history.extend([dict(tool_m=tool,goal_m=goal),dict(tool_m=initial[1],goal_m=prior["protocol"]["goals_m"][0])])
    hist = relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,route_history)
    teacher = relay.sim.source.radial.bc.teacher()
    if teacher["content_sha256"] != model["body"]["teacher_sha256"]:
        raise ValueError("Scoring teacher changed")
    offline = []
    origin = np.asarray(TEST["origin_mm"])/1000
    unit = np.asarray(TEST["direction"])/np.linalg.norm(TEST["direction"])
    for depth in TEST["depths_mm"]:
        delta = unit*depth/1000
        target = (origin+delta).tolist()
        spacing, = relay.cap.parent.gate.prior.rack.separation([target],hist,train)
        gap = min(math.dist(delta,r["delta_m"]) for r in train)
        historical_delta_gap = min(math.dist(delta,old) for old in hist[1])
        eligible = spacing["eligible"] and min(gap,historical_delta_gap)>=.004
        methods = {}
        if eligible:
            base = cap.indicator.previous.infer(combined["model"],query(origin.tolist(),target),origin.tolist(),target)
            for name,act in (("baseline",base),("adapted",infer(model,base,origin.tolist(),target))):
                error = math.dist(act["command_m"],origin+teacher["gain"]*delta) if act["command_m"] is not None else None
                methods[name] = dict(action=act,teacher_error_m=error)
        offline.append(dict(depth_mm=depth,goal_m=target,spacing=spacing,training_delta_gap_m=gap,
                            historical_delta_gap_m=historical_delta_gap,eligible=eligible,methods=methods,physical_passed=None))
    return dict(schema="daedalus.route_equivariant_adapter.v1",model=model,protocol=protocol,protocol_sha256=seal,
                route=rows,offline=offline,scope="Training labels come from a synthetic isotropic teacher. Radial coverage "
                "is a modeling assumption. Reused route uses actual lattice endpoints; separate test measures command error only.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
