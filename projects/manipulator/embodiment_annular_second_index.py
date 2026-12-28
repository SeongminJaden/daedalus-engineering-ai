"""A second segmented index from the first index's actual return state."""
import json

from . import embodiment_annular_return as returning
from . import embodiment_annular_return_duty as duty


arc, io = returning.arc, returning.io


def continued_start(old, ret, design):
    if (ret["design"] != design or not ret["passed"]
            or set(ret["checks"]) != arc.arms.loaded.choice.panel.GATES or not all(ret["checks"].values())
            or ret["predecessor_trace_sha256"] != old["segments"][-1]["run"]["trace_sha256"]):
        raise ValueError("Invalid return qualification")
    first_end = returning.start_state(old, ret["station_release"])
    if ret["start"] != first_end:
        raise ValueError("Return did not start at first index endpoint")
    r = ret["run"]
    arc.arms.loaded.enc.comparison.verify_trace(r, first_end)
    end = duty.state(r["trace"][-1])
    if r["trace"][-1]["tick"] != 64 or end["reference_q_rad"] != old["start"]["reference_q_rad"]:
        raise ValueError("Return did not recover station reference")
    return end


def replay(state, first, caps, mass, move):
    rows = []
    for original in first["segments"]:
        archived = original["run"]
        row = dict(goal_m=original["goal_m"], source_trace_sha256=archived["trace_sha256"],
                   status="blocked_predecessor", run=None, checks=None)
        rows.append(row)
        if state is None:
            continue
        if not original["endpoint"]["eligible"] or not all(original["endpoint"]["checks"].values()):
            raise ValueError("Original endpoint not qualified")
        target = archived["trace"][-1]["reference_q_rad"]
        run = move(state, target, row["goal_m"])
        if run["checks"]["completed"] and run["source_reference_sha256"] != archived["source_reference_sha256"]:
            raise ValueError("Changed reference trajectory")
        checks, state = arc.advance(run, state, target, caps, mass)
        row.update(run=run, checks=checks, status="passed" if state is not None else "failed")
    return rows, state


def summary(segments, path, complete, precision):
    runs = [seg["run"] for seg in segments if seg["run"]]
    return dict(physical_pass=complete, tracking_m=runs[-1]["trace"][-1]["error_m"] if complete else None,
                max_sampled_arc_m=path["max_arc_distance_m"] if complete else None,
                peak_requested_nm=max((r["peak_requested_nm"] for r in runs), default=None),
                peak_stress_pa=max((r["stress_pa"] for r in runs), default=None),
                strict_arc_pass=(path["max_arc_distance_m"] <= precision if complete else None))


def report(root=io.ROOT):
    ret, ring, dataset = [io.read(root,*ref) for ref in (duty.RETURN, returning.ARC,duty.duty.work.SOURCE)]
    p = ring["plan"]
    if (io.digest(p)!=ring["plan_sha256"] or ret["sources"][returning.ARC[0]]!=returning.ARC[1]
            or any(ret[k]!=v or p[k]!=v for k,v in dataset["protocol"].items())):
        raise ValueError("Incompatible archived protocol")
    strict = dataset["decisions"][duty.CONTEXT]
    arms = arc.arms
    enc = arms.loaded.enc
    src, dowel = enc.cam.seq.prior.replay.source, enc.cam.seq.prior.static.dowel
    nominal, prep = map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo, bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    original = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    short,_,_ = arms.short.intervention.design_pair(geo,bc,nominal)
    cases = {}
    for name, arm in zip(returning.prior.NAMES,(original,short),strict=True):
        first,c,design = ring["cases"][name],ret["cases"][name],dataset["designs"][name]
        start = continued_start(first,c,design)
        if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=p["limits"]:
            raise ValueError("Changed plant or limits")
        stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        def move(s,q,xyz):
            return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,s,q,xyz,arc.TICKS,
                    design["inertia_kg_m2"],prep,mass=p["payload_kg"])
        rows, end = replay(start, first,p["caps"],design["mass_kg"],move)
        path = arc.measured(arm,[r["run"] for r in rows if r["run"]],p["center_m"],p["radius_m"],p["start_rad"],p["sweep_rad"])
        threshold = strict["annular_caps"]["arc_m"]
        a = summary(first["segments"],first["segmented"],True,threshold)
        b = summary(rows,path,end is not None,threshold)
        arbor = strict["outcomes"][name+"/segmented"]["arbor"]["status"]
        cases[name] = dict(design=design,start=start,return_trace_sha256=c["run"]["trace_sha256"],
                           first=a, second=b,segments=rows,terminal=end,path=path,
                           separate_arbor_status=arbor,paired_strict_pass=bool(b["physical_pass"] and b["strict_arc_pass"] and arbor=="passed"))
    return dict(schema="daedalus.annular-second-index.v1",sources=dict([duty.RETURN,returning.ARC,duty.duty.work.SOURCE,
                src.parent.PREP,arms.loaded.source.AK70]),parent_plan_sha256=ring["plan_sha256"],
                protocol=dataset["protocol"],arc_cap_m=strict["annular_caps"]["arc_m"],cases=cases,
                scope="One repeated four-segment index with unchanged references and actual return handoff. "
                      "Distances sampled at controller ticks. Arbor precision is separate archived evidence. "
                      "No second return, inter-task transition, indefinite repetition or hardware evidence.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
