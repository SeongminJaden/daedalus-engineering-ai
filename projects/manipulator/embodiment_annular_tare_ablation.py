"""Matched two-knot diagnostic of preload and stiffness knowledge on one fixed plant."""
import itertools
import json
import math
from types import SimpleNamespace

from . import embodiment_annular_tare_index as prior


SOURCE = ("embodiment-annular-tare-index-v1.json",
          "47eec85b2d8b35238133914c6f2d9a9feddd84d4e615c87e37e0745a7a07bb23")


def controller_settings(plant, counts, reveal_preload, reveal_stiffness):
    p = plant.actual(0.) if reveal_preload else float(counts*prior.tare.STEP)
    k = plant.stiffness*plant.stiffness_factor if reveal_stiffness else plant.stiffness
    return p,k


def effects(rows, key):
    if any(r["observed_ticks"]!=32 for r in rows):
        return None
    y={(r["oracle_preload"],r["oracle_stiffness"]):r[key] for r in rows}
    baseline=y[False,False]
    return dict(preload_only_minus_baseline=y[True,False]-baseline,
                stiffness_only_minus_baseline=y[False,True]-baseline,
                interaction=y[True,True]-y[True,False]-y[False,True]+baseline)


def report(root=prior.io.ROOT):
    io,arc=prior.io,prior.arc
    refs=(SOURCE,prior.previous.returning.ARC,prior.tare.SOURCE)
    baseline,ring,bias=[io.read(root,*ref) for ref in refs]
    protocol=bias["plan"]
    reg=ring["plan"]
    original=ring["cases"]["145.462_mm"]
    first,second=original["segments"][:2]
    if (any(baseline["sources"][n]!=h for n,h in refs[1:]) or baseline["counts"]!=33 or baseline["factors"]!=[1.05,.95]
            or baseline["observed_ticks"]!=32 or io.digest(original["start"])!=baseline["start_sha256"]
            or baseline["segments"][1]["sampled_arc_pass"] or baseline["design"]!=protocol["design"]):
        raise ValueError("Changed ablation control")
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design=baseline["design"]
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=protocol["limits"]:
        raise ValueError("Changed plant or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=prior.previous.Spring(*baseline["nominal_spring"],*baseline["factors"])
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    cases=[]
    for oracle_p,oracle_k in itertools.product((False,True), repeat=2):
        p,k=controller_settings(plant,baseline["counts"],oracle_p,oracle_k)
        hook=SimpleNamespace(nominal=lambda q:p-k*q,actual=plant.actual)
        reuse=not (oracle_p or oracle_k)
        def move(state,target,goal):
            if reuse:
                return baseline["segments"][1]["run"]
            return enc.route.drain.loaded.timed.prior.mass_plant.movement(
                arm,arm,stock,state,target,goal,16,design["inertia_kg_m2"],prep,mass=protocol["payload_kg"],shoulder_spring=hook)
        initial=(baseline["segments"][0]["run"] if reuse else
                 move(original["start"],first["run"]["trace"][-1]["reference_q_rad"],first["goal_m"]))
        rows,end=prior.continue_index(initial,[first,second],original["start"],move,measure,protocol["caps"],
                                      design["mass_kg"],baseline["arc_cap_m"])
        if reuse and io.encode(rows)!=io.encode(baseline["segments"][:2]):
            raise ValueError("Different baseline checks or paths")
        runs=[s["run"] for s in rows if s["run"]]
        torques=[x["command"]["applied_nm"][1] for run in runs for x in run["trace"] if x["command"]]
        rms=math.sqrt(math.fsum(t*t for t in torques)/len(torques))
        rowsummary=dict(oracle_preload=oracle_p,oracle_stiffness=oracle_k,baseline_reused=reuse,controller_preload_nm=p,
                        controller_stiffness_nm_per_rad=k,segments=rows,observed_ticks=len(torques),passed=end is not None,
                        observed_max_arc_m=max(r["max_sampled_arc_m"] for r in rows if r["run"]),
                        second_endpoint_error_m=runs[-1]["trace"][-1]["error_m"] if len(torques)==32 else None,
                        peak_requested_nm=max(r["peak_requested_nm"] for r in runs),peak_stress_pa=max(r["stress_pa"] for r in runs),
                        min_gap_mm=min(r["min_gap_mm"] for r in runs),shoulder_rms_nm=rms,
                        within_rms_budget=rms<=baseline["shoulder_rms_cap_nm"])
        cases.append(rowsummary)
    return dict(schema="daedalus.annular-tare-ablation.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                design=design,plant=dict(nominal=baseline["nominal_spring"],factors=baseline["factors"]),start_sha256=baseline["start_sha256"],
                reference_sha256=[knot["run"]["source_reference_sha256"] for knot in (first,second)],
                caps=protocol["caps"],arc_cap_m=baseline["arc_cap_m"],shoulder_rms_cap_nm=baseline["shoulder_rms_cap_nm"],cases=cases,
                arc_error_contrasts_m=effects(cases,"observed_max_arc_m"),endpoint_error_contrasts_m=effects(cases,"second_endpoint_error_m"),
                scope="Diagnostic oracle knowledge on one reused failure, fixed actual plant and identical start/reference. "
                      "Each controller carries its own achieved state between knots. No parameter identification, "
                      "physical sensor validation, later segments, thermal or whole-route assessment.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
