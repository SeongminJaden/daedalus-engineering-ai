"""Finite-resolution tare study for a fixed spring build, controller and two indexed knots."""
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_tare_index as prior

io,arc=prior.io,prior.arc
SOURCE=("embodiment-annular-tare-ablation-v1.json",
        "9a61c74092c3b94801f713a2f8f05572a1287d20af1d058ea896a010ff851256")
STEPS=tuple(map(Decimal,(".010",".005",".002")))
BOUND=Decimal(".020")


def counts(preload, bias, step):
    def q(raw):
        return int((raw/step).to_integral_value(rounding=ROUND_HALF_UP))
    unloaded,loaded=q(bias),q(bias+preload)
    return dict(unloaded=unloaded,loaded=loaded,difference=loaded-unloaded,
                estimate_nm=format(step*(loaded-unloaded),".3f"))


def partition(preload,step):
    if step not in STEPS or not preload.is_finite():
        raise ValueError("Invalid registered resolution or preload")
    cuts={-BOUND,BOUND}
    for offset in (Decimal(0),preload):
        for i in range(math.floor((offset-BOUND)/step)-1,math.ceil((offset+BOUND)/step)+1):
            b=(Decimal(i)+Decimal(".5"))*step-offset
            if -BOUND < b < BOUND:
                cuts.add(b)
    ordered=sorted(cuts)
    cells=[dict(kind="boundary",bias_nm=str(b),**counts(preload,b,step)) for b in ordered]
    cells.extend(dict(kind="open_interval",bounds_nm=[str(a),str(b)],**counts(preload,(a+b)/2,step))
                 for a,b in zip(ordered,ordered[1:]))
    return cells


def report(root=io.ROOT):
    refs=(SOURCE,prior.tare.SOURCE,prior.previous.returning.ARC)
    old,bias,ring=[io.read(root,*ref) for ref in refs]
    p=bias["plan"]
    design=old["design"]
    reg=ring["plan"]
    original=ring["cases"]["145.462_mm"]
    first,second=original["segments"][:2]
    if (any(old["sources"][n]!=h for n,h in refs[1:]) or old["start_sha256"]!=io.digest(original["start"])
            or design!=p["design"] or old["plant"]["factors"]!=[1.05,.95] or old["plant"]["nominal"]!=p["nominal_spring"]
            or old["reference_sha256"]!=[s["run"]["source_reference_sha256"] for s in (first,second)]):
        raise ValueError("Incompatible two-knot study")
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=p["limits"]:
        raise ValueError("Different arm or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=prior.previous.Spring(*p["nominal_spring"],*old["plant"]["factors"])
    preload=Decimal(str(plant.preload))*Decimal(str(plant.preload_factor))
    cells={str(step):partition(preload,step) for step in STEPS}
    estimates=sorted({r["estimate_nm"] for rows in cells.values() for r in rows})
    cached={}
    for c in old["cases"]:
        if not c["oracle_stiffness"] and c["controller_stiffness_nm_per_rad"]==plant.stiffness:
            cached[c["controller_preload_nm"]]=[seg["run"] for seg in c["segments"]]
    for c in bias["cases"]:
        if tuple(c["factors"])==(plant.preload_factor,plant.stiffness_factor):
            cached.setdefault(c["estimated_preload_nm"],[c["run"]])
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    executions={}
    for estimate in estimates:
        sensed=float(estimate)
        hook=SimpleNamespace(nominal=lambda q:sensed-plant.stiffness*q,actual=plant.actual)
        donors=cached.get(sensed,[])
        def simulate(state,target,goal):
            return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,16,
                    design["inertia_kg_m2"],prep,mass=p["payload_kg"],shoulder_spring=hook)
        def advance(state,target,goal):
            return donors[1] if len(donors)>1 else simulate(state,target,goal)
        r=donors[0] if donors else simulate(original["start"],first["run"]["trace"][-1]["reference_q_rad"],first["goal_m"])
        rows,end=prior.continue_index(r,[first,second],original["start"],advance,measure,p["caps"],design["mass_kg"],old["arc_cap_m"])
        runs=[s["run"] for s in rows if s["run"]]
        motor=[x["command"]["applied_nm"][1] for run in runs for x in run["trace"] if x["command"]]
        rms=math.sqrt(math.fsum(v*v for v in motor)/len(motor))
        executions[estimate]=dict(segments=rows,reused_trace_ids=[run["trace_sha256"] for run in donors[:len(runs)]],
                                  max_sampled_arc_m=max(s["max_sampled_arc_m"] for s in rows if s["run"]),
                                  shoulder_rms_nm=rms,passed=end is not None and rms<=old["shoulder_rms_cap_nm"],
                                  second_endpoint_error_m=runs[-1]["trace"][-1]["error_m"] if len(motor)==32 else None)
    resolution={}
    for step,rows in cells.items():
        keys=sorted({r["estimate_nm"] for r in rows})
        worst=max(keys,key=lambda k:executions[k]["max_sampled_arc_m"])
        resolution[step]=dict(cells=rows,estimates_nm=keys,all_pass=all(executions[k]["passed"] for k in keys),
                              worst_arc_estimate_nm=worst,worst_arc_m=executions[worst]["max_sampled_arc_m"])
    return dict(schema="daedalus.annular-tare-resolution.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                design=design,build_factors=old["plant"]["factors"],start_sha256=old["start_sha256"],
                reference_sha256=old["reference_sha256"],preload_nm=str(preload),bias_range_nm=[str(-BOUND),str(BOUND)],
                nominal_stiffness_nm_per_rad=plant.stiffness,arc_cap_m=old["arc_cap_m"],rms_cap_nm=old["shoulder_rms_cap_nm"],
                resolutions=resolution,executions=executions,scope="Same previously studied build and two knots. "
                "Separately quantize true zero and spring-only load with the same constant bias; nearest, ties away "
                "from zero. Controller uses their difference times resolution. Exact same plant and numeric controller "
                "can reuse an oracle-origin trace when that value is independently obtainable from the sensor. "
                "No bias drift, extra noise, broader build coverage, later motion or hardware validation.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
