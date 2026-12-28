"""Second four-knot index with the same tared controller and actual return handoff."""
import json
import math
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_tare_return as returning

route,io,arc=returning.route,returning.io,returning.arc
SOURCE=("embodiment-annular-tare-return-v1.json",
        "1d03eb61f787d9df2277b5cec863aabcb6be5c48d88683396fe3f41955645efb")


def return_end(r, first_end, last_index_id, ref):
    if first_end is None or r["status"]!="passed":
        return None
    if (not r["combined_shoulder_rms_pass"] or not r["return_shoulder_rms_pass"]
            or set(r["physical_checks"])!=arc.arms.loaded.choice.panel.GATES or not all(r["physical_checks"].values())):
        return None
    run=r["run"]
    if (r["start"]!=first_end or r["predecessor_trace_sha256"]!=last_index_id or run["source_reference_sha256"]!=ref
            or run["trace"][-1]["tick"]!=64):
        raise ValueError("Incorrect indexed return handoff or reference")
    arc.arms.loaded.enc.comparison.verify_trace(run,first_end)
    end=returning.accounting.state(run["trace"][-1])
    if end!=r["terminal"]:
        raise ValueError("Stored terminal mismatches achieved return")
    return end


def rms(runs):
    commands=[r["command"]["applied_nm"] for run in runs for r in run["trace"] if r["command"] is not None]
    return [math.sqrt(math.fsum(t*t for t in col)/len(commands)) for col in zip(*commands,strict=True)]


def report(root=io.ROOT):
    refs=(SOURCE,returning.SOURCE,route.SOURCE,route.prior.previous.returning.ARC)
    old,idx,res,ring=[io.read(root,*ref) for ref in refs]
    if (any(old["sources"][n]!=h for n,h in refs[1:3]) or idx["sources"][refs[3][0]]!=refs[3][1]
            or old["design"]!=idx["design"] or old["build_factors"]!=idx["build_factors"]
            or route.estimates(res)!=old["estimates_nm"] or old["task_caps"]!=idx["task_caps"]):
        raise ValueError("Inconsistent design, task or calibration")
    original=ring["cases"]["145.462_mm"]
    reg=ring["plan"]
    if idx["reference_sha256"]!=[s["run"]["source_reference_sha256"] for s in original["segments"]]:
        raise ValueError("Incorrect indexing references")
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design=old["design"]
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=idx["limits"]:
        raise ValueError("Different physical model")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=route.prior.previous.Spring(*old["nominal_spring"],*old["build_factors"])
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    results={}
    for key in old["estimates_nm"]:
        case=idx["cases"][key]
        prefix=res["executions"][key]
        r=old["cases"][key]
        first_end=returning.qualified_start(case,prefix,original["start"],idx["reference_sha256"])
        if first_end is None:
            results[key]=dict(status="blocked_index",six_second_rms_nm=None)
            continue
        start=return_end(r,first_end,case["suffix"][-1]["run"]["trace_sha256"],old["reference_sha256"])
        if start is None:
            results[key]=dict(status="blocked_return",six_second_rms_nm=None)
            continue
        hook=SimpleNamespace(nominal=lambda q:float(key)-plant.stiffness*q,actual=plant.actual)
        def move(state,target,goal):
            return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,16,
                    design["inertia_kg_m2"],prep,mass=old["payload_kg"],shoulder_spring=hook)
        knots=original["segments"]
        if not knots[0]["endpoint"]["eligible"] or not all(knots[0]["endpoint"]["checks"].values()):
            raise ValueError("Unqualified first reference")
        first=move(start,knots[0]["run"]["trace"][-1]["reference_q_rad"],knots[0]["goal_m"])
        rows,end=route.prior.continue_index(first,knots,start,move,measure,old["task_caps"],design["mass_kg"],idx["arc_cap_m"])
        observed=[s["run"] for s in rows if s["run"]]
        before=[s["run"] for s in prefix["segments"]+case["suffix"]]+[r["run"]]
        last=rms(observed)
        all_rms=rms(before+observed) if end is not None else None
        passed=end is not None and max(last[1],all_rms[1])<=old["shoulder_rms_cap_nm"]
        results[key]=dict(status="passed" if passed else "failed",start=start,prerequisite_trace_ids=[s["trace_sha256"] for s in before],
                          segments=rows,terminal=end,observed_second_index_path=measure(observed),
                          observed_second_index_rms_nm=last,six_second_rms_nm=all_rms,
                          endpoint_error_m=observed[-1]["trace"][-1]["error_m"] if end is not None else None,
                          peak_requested_nm=max(run["peak_requested_nm"] for run in observed),
                          peak_stress_pa=max(run["stress_pa"] for run in observed))
    return dict(schema="daedalus.annular-tare-repeat.v1",sources=dict((*refs,src.parent.PREP,arms.loaded.source.AK70)),
                design=design,build_factors=old["build_factors"],nominal_spring=old["nominal_spring"],estimates_nm=old["estimates_nm"],
                reference_sha256=idx["reference_sha256"],task_caps=old["task_caps"],arc_cap_m=idx["arc_cap_m"],
                shoulder_rms_cap_nm=old["shoulder_rms_cap_nm"],cases=results,
                scope="Index, return and second index from measured simulation states; no reset or reused second index. "
                      "Sampled arc gates at controller states. Six seconds exclude original approach and station hold. "
                      "No second return, indefinite operation, bias drift, installed spring or thermal evidence.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
