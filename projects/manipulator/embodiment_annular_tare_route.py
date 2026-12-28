"""Continue both finite-tare estimates from their independently achieved second knots."""
import json
import math
from decimal import Decimal
from types import SimpleNamespace

from . import embodiment_annular_tare_resolution as resolution

prior,io,arc=resolution.prior,resolution.io,resolution.arc
SOURCE=("embodiment-annular-tare-resolution-v1.json",
        "791cc585b2a0d15e8dc6d056e70ded31fe8b9bd12c5f00a60879bfb0cc72537b")


def estimates(doc):
    reg=doc["resolutions"]["0.005"]
    cells=resolution.partition(Decimal(doc["preload_nm"]),Decimal(".005"))
    keys=sorted({c["estimate_nm"] for c in cells})
    if reg["cells"]!=cells or reg["estimates_nm"]!=keys or keys!=["0.335","0.340"]:
        raise ValueError("Changed finite-tare roster")
    return keys


def prefix_state(saved, original, start, measure, caps, mass, arc_cap):
    recorded=saved["segments"]
    rows,end=prior.continue_index(recorded[0]["run"],original[:2],start,lambda *_:recorded[1]["run"],
                                  measure,caps,mass,arc_cap)
    if io.encode(rows)!=io.encode(recorded) or end is None or not saved["passed"]:
        raise ValueError("Unqualified or mismatched two-knot donor")
    return end


def report(root=io.ROOT):
    refs=(SOURCE,prior.tare.SOURCE,prior.previous.returning.ARC)
    doc,bias,ring=[io.read(root,*ref) for ref in refs]
    p=bias["plan"]
    reg=ring["plan"]
    orig=ring["cases"]["145.462_mm"]
    knots=orig["segments"]
    if (any(doc["sources"][n]!=v for n,v in refs[1:]) or doc["start_sha256"]!=io.digest(orig["start"])
            or doc["design"]!=p["design"] or doc["reference_sha256"]!=[s["run"]["source_reference_sha256"] for s in knots[:2]]
            or doc["nominal_stiffness_nm_per_rad"]!=p["nominal_spring"][1]):
        raise ValueError("Unmatched archived arm, start or references")
    keys=estimates(doc)
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design=doc["design"]
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=p["limits"]:
        raise ValueError("Different physical model")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=prior.previous.Spring(*p["nominal_spring"],*doc["build_factors"])
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    cases={}
    for key in keys:
        saved=doc["executions"][key]
        state=prefix_state(saved,knots,orig["start"],measure,p["caps"],design["mass_kg"],doc["arc_cap_m"])
        hook=SimpleNamespace(nominal=lambda q:float(key)-plant.stiffness*q,actual=plant.actual)
        def move(s,q,goal):
            return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,s,q,goal,16,
                    design["inertia_kg_m2"],prep,mass=p["payload_kg"],shoulder_spring=hook)
        third=knots[2]
        if not third["endpoint"]["eligible"] or not all(third["endpoint"]["checks"].values()):
            raise ValueError("Third knot static endpoint not qualified")
        initial=move(state,third["run"]["trace"][-1]["reference_q_rad"],third["goal_m"])
        suffix,end=prior.continue_index(initial,knots[2:],state,move,measure,p["caps"],design["mass_kg"],doc["arc_cap_m"])
        for i,s in enumerate(suffix,3):
            s["knot"]=i
        prefix=[s["run"] for s in saved["segments"]]
        runs=prefix+[s["run"] for s in suffix if s["run"]]
        motor=[row["command"]["applied_nm"] for run in runs for row in run["trace"] if row["command"]]
        rms=[math.sqrt(math.fsum(x*x for x in axis)/len(motor)) for axis in zip(*motor)]
        completed=end is not None
        full_rms_pass=rms[1]<=doc["rms_cap_nm"] if completed else None
        cases[key]=dict(reused_prefix_trace_sha256=[r["trace_sha256"] for r in prefix],achieved_second_end=state,suffix=suffix,
                        terminal=end,complete=completed,full_index_pass=completed and full_rms_pass,
                        observed_ticks=len(motor),observed_path=measure(runs),observed_rms_nm=rms,
                        full_index_shoulder_rms_pass=full_rms_pass,final_error_m=runs[-1]["trace"][-1]["error_m"] if completed else None,
                        observed_peak_requested_nm=max(r["peak_requested_nm"] for r in runs),
                        observed_peak_stress_pa=max(r["stress_pa"] for r in runs))
    return dict(schema="daedalus.annular-tare-route.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                design=design,build_factors=doc["build_factors"],sensor_resolution_nm=.005,estimates_nm=keys,
                arc_cap_m=doc["arc_cap_m"],shoulder_rms_cap_nm=doc["rms_cap_nm"],task_caps=p["caps"],limits=p["limits"],
                start_sha256=doc["start_sha256"],reference_sha256=[s["run"]["source_reference_sha256"] for s in knots],
                cases=cases,all_estimates_pass=all(c["full_index_pass"] for c in cases.values()),
                scope="Same single plant, stationary common bias +/-0.020 N m and four-segment simulated route. "
                      "The two reused prefix traces per estimate are independently verified against their actual "
                      "release and segment references. No reset, bias drift, continuous-arc or return-motion claim.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
