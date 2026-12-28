"""Replay the signed upper drift boundary's previously unassessed estimate."""
import json
from decimal import Decimal
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_tare_drift as drift
from . import embodiment_annular_tare_repeat as repeat

route,io,arc=repeat.route,repeat.io,repeat.arc
SOURCE=("embodiment-annular-tare-drift-v1.json",
        "160841307dbbe273de231d92f13d5622e3e2a5182f7a6d224ede692882b5dd49")


def reading(doc):
    upper=Decimal(doc["drift_interval_nm"]["upper"])
    hits=[r for r in doc["boundary_witnesses"] if r["side"]=="upper" and Decimal(r["drift_nm"])==upper]
    if len(hits)!=1 or doc["drift_interval_nm"]["upper_inclusive"]:
        raise ValueError("Wrong boundary")
    w=hits[0]
    bias=Decimal(w["tare_bias_nm"])
    tare=drift.quantize(bias)
    loaded=drift.quantize(Decimal(doc["preload_nm"])+bias+upper)
    estimate=(loaded-tare)*drift.STEP
    if (estimate!=Decimal(".345") or Decimal(w["estimate_nm"])!=estimate or tare!=w["tare_counts"]
            or loaded!=w["loaded_counts"] or w["evidence"]!="unassessed"):
        raise ValueError("Changed signed reading")
    return w,float(estimate)


def sequence(start, index, back, rms_cap):
    phases={}
    state=start
    combined=[]
    for name,action in (("first_index",index),("return",back),("second_index",index)):
        if state is None:
            phases[name]=dict(status="blocked_predecessor",runs=None)
            continue
        result,end,runs=action(state)
        combined.extend(runs)
        phase_rms=repeat.rms(runs)
        cumulative=repeat.rms(combined)
        eligible=end is not None and phase_rms[1]<=rms_cap and cumulative[1]<=rms_cap
        result.update(status="passed" if eligible else "failed",start=state,
                      observed_phase_rms_nm=phase_rms,observed_cumulative_rms_nm=cumulative)
        phases[name]=result
        state=end if eligible else None
    duration=sum(r["trace"][-1]["tick"] for r in combined)
    return dict(phases=phases,terminal=state,observed_ticks=duration,
                six_second_rms_nm=repeat.rms(combined) if duration==192 else None,passed=state is not None)


def report(root=io.ROOT):
    refs=(SOURCE,drift.REPEAT,drift.RESOLUTION,route.prior.previous.returning.ARC,repeat.returning.accounting.RETURN)
    saved,old,res,ring,ret=[io.read(root,*ref) for ref in refs]
    w,estimate=reading(saved)
    if (any(saved["sources"][n]!=h for n,h in refs[1:3]) or old["sources"][refs[3][0]]!=refs[3][1]
            or res["design"]!=saved["design"] or old["design"]!=res["design"] or old["build_factors"]!=res["build_factors"]):
        raise ValueError("Incompatible witness or design")
    result,extra_sources=replay(old,res,ring,ret,old["build_factors"],estimate)
    return dict(schema="daedalus.annular-tare-witness.v1",sources=dict((*refs,*extra_sources)),
                witness=w,design=old["design"],build_factors=old["build_factors"],nominal_spring=old["nominal_spring"],
                start_sha256=res["start_sha256"],arc_cap_m=old["arc_cap_m"],shoulder_rms_cap_nm=old["shoulder_rms_cap_nm"],
                caps=ring["plan"]["caps"],limits=ring["plan"]["limits"],result=result,
                scope="One upper-bound witness on the previously studied build. Drift occurs between the two "
                      "calibration readings; the resulting controller estimate is fixed for all executed intervals. "
                      "Point-to-point return and sampled arc requirements are unchanged. No other drift or build tested.")


def replay(old,res,ring,ret,factors,estimate):
    name="145.462_mm"
    orig=ring["cases"][name]
    control=ret["cases"][name]
    knots=orig["segments"]
    reg=ring["plan"]
    design=old["design"]
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if (control["station_release"]!=orig["start"] or io.digest(orig["start"])!=res["start_sha256"]
            or geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or control["design"]!=design
            or prep["limits"]!=ret["limits"] or reg["caps"]!=old["task_caps"] or reg["payload_kg"]!=ret["payload_kg"]
            or old["reference_sha256"]!=[s["run"]["source_reference_sha256"] for s in knots]):
        raise ValueError("Unmatched task, plant or release")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=route.prior.previous.Spring(*old["nominal_spring"],*factors)
    hook=SimpleNamespace(nominal=lambda q:estimate-plant.stiffness*q,actual=plant.actual)
    def move(state,target,goal,ticks=16):
        return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,ticks,
                design["inertia_kg_m2"],prep,mass=ret["payload_kg"],shoulder_spring=hook)
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    def index(state):
        if not knots[0]["endpoint"]["eligible"]:
            raise ValueError("Unqualified initial endpoint")
        initial=move(state,knots[0]["run"]["trace"][-1]["reference_q_rad"],knots[0]["goal_m"])
        segs,end=route.prior.continue_index(initial,knots,state,move,measure,reg["caps"],design["mass_kg"],old["arc_cap_m"])
        runs=[s["run"] for s in segs if s["run"]]
        return dict(segments=segs,observed_path=measure(runs)),end,runs
    def back(state):
        r=move(state,control["target_q_rad"],ret["goal_m"],64)
        enc.comparison.verify_trace(r,state)
        if r["checks"]["completed"] and r["source_reference_sha256"]!=control["run"]["source_reference_sha256"]:
            raise ValueError("Changed return reference")
        checks={k:v for k,v in r["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        caps=reg["caps"]
        checks.update(mass=design["mass_kg"]<=caps["mass_kg"],torque_budget=r["peak_requested_nm"]<=caps["requested_torque_nm"],
                      stress_budget=r["stress_pa"]<=caps["stress_pa"])
        if set(checks)!=arms.loaded.choice.panel.GATES:
            raise ValueError("Wrong return gates")
        end=repeat.returning.accounting.state(r["trace"][-1]) if all(checks.values()) else None
        return dict(run=r,checks=checks),end,[r]
    return sequence(orig["start"],index,back,old["shoulder_rms_cap_nm"]), (src.parent.PREP,arms.loaded.source.AK70)


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
