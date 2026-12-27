"""Geometry-only admissibility for an authored modular fixture datum lattice."""
import itertools
import math
from collections import Counter
from core.assembly import forward_kinematics
from . import embodiment_stepped_gauge_transfer as previous

io,relay,grid,lesson=previous.io,previous.relay,previous.grid,previous.lesson
BOBBIN,ADAPTER,EJECTOR,UPPER_RELAY=previous.BOBBIN,previous.ADAPTER,previous.EJECTOR,previous.UPPER_RELAY
STEP=("embodiment-stepped-gauge-transfer-v1.json","8ddf8edf4415cd1b20dafbc10bb475962dafef2981c554249a962b3d65841f97")
PLAN=dict(origin_mm=[400,120,20],pitch_mm=[25,25,25],counts=[5,5,4],
          frame="arm base",rationale="Synthetic modular plate hole pitch and four standoff heights.",
          ordering="minimum worst Cartesian displacement from either commissioned TCP, then lexicographic XYZ")
def geometry_inputs():
    refs=(grid.lower.YAW,grid.YAW,grid.indicator.prior.UPPER,grid.indicator.lower.indicator.LOW,
          grid.lower.TARGET,relay.RESET,relay.SOCKET,relay.MID,relay.socket.CONTROL,grid.LOWER_RELAY,UPPER_RELAY,
          grid.indicator.lower.indicator.PREVIOUS,grid.indicator.CONTROL)
    lo,hi,hi_plant,lo_plant,old,reset,sockets,mid,excluded,lo_relay,hi_relay,lo_original,hi_original=map(io.pinned,refs)
    hist,train,_,_,policy,_,_=relay.socket.previous.registry()
    append=relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for r in c["checks"]]
    extra.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    goal=reset["protocol"]["task_goal_m"]
    extra.extend(dict(goal_m=goal,tool_m=b["result"]["tool_m"]) for b in reset["rows"])
    hist=append(hist,extra)
    p=old["registration"]["body"]
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"]:
        raise ValueError("Different frozen exclusion bank")
    extra=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in p["candidates"] for r in c["checks"]]
    for doc in (lo,hi,lo_plant,hi_plant):
        extra.append(dict(goal_m=goal,tool_m=doc["result"]["tool_m"]))
    for doc in (lo_relay,hi_relay,lo_original,hi_original):
        c,=doc["registration"]["body"]["candidates"]
        extra.append(dict(goal_m=c["goal_m"],tool_m=c["checks"][0]["tool_m"]))
    hist=append(hist,extra)
    bobbin=io.pinned(BOBBIN)
    earlier=bobbin["registration"]["body"]
    if (io.digest(earlier)!=bobbin["registration"]["sha256"] or earlier["history_sha256"]!=io.digest(hist)
            or earlier["training_exclusion_sha256"]!=io.digest(train) or earlier["model_sha256"]!=policy["model_sha256"]):
        raise ValueError("Changed preceding task bank or learned model")
    hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in earlier["candidates"] for r in c["checks"]])
    flange=io.pinned(lesson.FLANGE)["registration"]
    f=flange["body"]
    adapted=io.pinned(ADAPTER)
    model=adapted["model"]
    if (io.digest(f)!=flange["sha256"] or f["history_sha256"]!=io.digest(hist)
            or f["training_exclusion_sha256"]!=io.digest(train) or io.digest(model["body"])!=model["sha256"]
            or model["body"]["parent_sha256"]!=p["model_sha256"] or model["body"]["training_count"]!=30
            or io.digest(adapted["protocol"])!=adapted["protocol_sha256"]):
        raise ValueError("Different exclusion history or sealed model")
    additions=[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in f["candidates"] for r in c["checks"]]
    additions.extend(adapted["protocol"]["cases"])
    hist=append(hist,additions)
    preceding=io.pinned(EJECTOR)["registration"]
    prior_protocol=preceding["body"]
    if (io.digest(prior_protocol)!=preceding["sha256"] or prior_protocol["history_sha256"]!=io.digest(hist)
            or prior_protocol["training_exclusion_sha256"]!=io.digest(train)
            or prior_protocol["combined_model_sha256"]!=model["sha256"]):
        raise ValueError("Changed ejector history or checkpoint")
    hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"])
                      for c in prior_protocol["candidates"] for r in c["checks"]])
    step=io.pinned(STEP)["registration"]
    if (io.digest(step["body"])!=step["sha256"] or step["body"]["history_sha256"]!=io.digest(hist)
            or step["body"]["training_exclusion_sha256"]!=io.digest(train)):
        raise ValueError("Different stepped-gauge exclusion bank")
    hist=append(hist,[dict(goal_m=c["goal_m"],tool_m=r["tool_m"]) for c in step["body"]["candidates"] for r in c["checks"]])
    starts=[]
    for d,plant,control in ((lo,lo_plant,lo_relay),(hi,hi_plant,hi_relay)):
        state=relay.cap.verify_release(d)
        ident=d["identity"]
        bc,geo=relay.sim.source.radial.bc,relay.sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),plant["section_mm"])
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if (geo.properties(arm)!=plant["properties"] or ident!=plant["identity"] or tool!=d["result"]["tool_m"]
                or control["result"]["start"]!=dict(identity=ident,release_sha256=io.digest(state))
                or any(d["task_protocol"][k]!=p[k] or p[k]!=policy[k] for k in ("caps","limits","payload_kg","model_sha256"))):
            raise ValueError("Unmatched release, dynamics or frozen policy")
        starts.append((arm,tool,state,ident))
    return starts,hist,train,dict((*refs,BOBBIN,lesson.FLANGE,ADAPTER,EJECTOR,STEP))


def evaluate(plan,starts,hist,train):
    if len(starts)!=2 or len({ident["arm_sha256"] for _,_,_,ident in starts})!=2:
        raise ValueError("Expected two distinct designs")
    axes=[range(n) for n in plan["counts"]]
    cells=[]
    for indices in itertools.product(*axes):
        mm=[o+i*p for o,i,p in zip(plan["origin_mm"],indices,plan["pitch_mm"],strict=True)]
        goal=[v/1000 for v in mm]
        spacing,=relay.cap.parent.gate.prior.rack.separation([goal],hist,train)
        failures=[]
        if spacing["historical_gap_m"]<relay.cap.parent.gate.prior.rack.TASK["min_historical_goal_m"]:
            failures.append("historical_goal")
        if spacing["train_gap_m"]<relay.cap.parent.gate.prior.rack.dev.replay.policy.SPACING:
            failures.append("training_goal")
        checks=[]
        for arm,tool,state,ident in starts:
            delta=[g-t for g,t in zip(goal,tool,strict=True)]
            gap=min(math.dist(delta,r["delta_m"]) for r in train)
            center,radius=relay.socket._reach_sphere(arm)
            reach_margin=radius-math.dist(goal,center)
            issues=[]
            if gap<.004:
                issues.append("training_displacement")
            try:
                relay.sim.axis.edge.reject_overlap(goal,tool,hist)
            except ValueError:
                issues.append("historical_overlap")
            if reach_margin<0:
                issues.append("outside_outer_reach")
            if not arm.within_limits(state["q_rad"],tol=0):
                issues.append("start_joint_limits")
            failures.extend(issues)
            checks.append(dict(arm_sha256=ident["arm_sha256"],travel_m=math.dist(goal,tool),training_delta_gap_m=gap,
                               outer_reach_margin_m=reach_margin,failed=issues))
        cells.append(dict(xyz_mm=mm,historical_goal_gap_m=spacing["historical_gap_m"],training_goal_gap_m=spacing["train_gap_m"],
                          designs=checks,failed=sorted(set(failures)),eligible=not failures,
                          worst_travel_m=max(x["travel_m"] for x in checks)))
    eligible=[c for c in cells if c["eligible"]]
    choice=min(eligible,key=lambda c:(c["worst_travel_m"],c["xyz_mm"]),default=None)
    return dict(cells=cells,total=len(cells),admitted=len(eligible),rejected=len(cells)-len(eligible),
                failure_site_counts=dict(Counter(reason for c in cells for reason in c["failed"])),
                admitted_by_height_mm={str(z):sum(c["eligible"] for c in cells if c["xyz_mm"][2]==z)
                                       for z in sorted({c["xyz_mm"][2] for c in cells})},
                recommended_xyz_mm=choice["xyz_mm"] if choice else None,
                recommended_worst_travel_m=choice["worst_travel_m"] if choice else None)


def audit():
    starts,hist,train,refs=geometry_inputs()
    protocol=dict(plan=PLAN,sources=refs,history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),
                  starts=[dict(identity=i,tool_m=t,release_sha256=io.digest(s)) for _,t,s,i in starts],
                  thresholds=dict(historical_goal_m=relay.cap.parent.gate.prior.rack.TASK["min_historical_goal_m"],
                                  training_goal_m=relay.cap.parent.gate.prior.rack.dev.replay.policy.SPACING,
                                  training_delta_m=.004))
    seal=io.digest(protocol)
    return dict(schema="daedalus.fixture_lattice_admission.v1",protocol=protocol,protocol_sha256=seal,
                screening=evaluate(PLAN,starts,hist,train),policy_queries=0,plant_runs=0,
                scope="Discrete synthetic fixture admission only. Outer reach sphere is necessary for endpoint reachability. "
                      "Policy support, endpoint IK, collision-free travel, loads and physical task success remain unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
