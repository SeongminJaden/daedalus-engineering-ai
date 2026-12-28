"""Bias sensitivity of single-reading preload calibration on two interior spring builds."""
import json
import math
from types import SimpleNamespace

from . import embodiment_annular_spring_calibration as calibration

previous = calibration.previous
SOURCE = ("embodiment-annular-spring-calibration-v1.json",
          "922d361d81303bfdb961fbf369e9948629b84c3ef93e4805422449d16abb3b64")
PAIRS = ((.95, 1.05), (1.05, .95))
BIASES_NM = (0., -.02, .02)


def read_biased(plant_torque, bias_nm):
    if not math.isfinite(bias_nm):
        raise ValueError("Invalid sensor bias")
    return calibration.read_at_zero(lambda angle: plant_torque(angle)+bias_nm)


def report(root=previous.io.ROOT):
    io,arc=previous.io,previous.arc
    refs=(SOURCE,calibration.SOURCE,previous.SOURCE,previous.returning.ARC)
    earlier,old,spec,ring=[io.read(root,*r) for r in refs]
    name="145.462_mm"
    first=ring["cases"][name]
    seg=first["segments"][0]
    original=seg["run"]
    if (any(earlier["sources"][k]!=v for k,v in refs[1:]) or old["protocol"]!=ring["plan"]
            or old["start"]!=first["start"] or io.digest(first["start"])!=earlier["start_sha256"]
            or earlier["reference_sha256"]!=original["source_reference_sha256"] or earlier["goal_m"]!=seg["goal_m"]
            or earlier["design"]!=old["design"] or not seg["endpoint"]["eligible"]
            or earlier["observation"]["resolution_nm"]!=float(calibration.RESOLUTION_NM)
            or earlier["nominal_stiffness_nm_per_rad"]!=spec["selected"][1]):
        raise ValueError("Unmatched calibration or segment")
    tested={tuple(row["factors"]) for row in old["cases"].values() if row["factors"]}
    if tested.intersection(PAIRS):
        raise ValueError("Build previously simulated")
    previous.verify_control(old["cases"]["unassisted"]["run"],original)
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design=earlier["design"]
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=old["protocol"]["limits"]:
        raise ValueError("Different arm or physical limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    target=original["trace"][-1]["reference_q_rad"]
    plan=dict(build_factors=PAIRS,sensor_bias_nm=BIASES_NM,registration_rule="Opposed midpoints between nominal and tolerance endpoints; all cases.",
              observation=earlier["observation"],start_sha256=earlier["start_sha256"],reference_sha256=earlier["reference_sha256"],
              design=design,goal_m=seg["goal_m"],duration_ticks=16,nominal_spring=spec["selected"],caps=old["protocol"]["caps"],
              limits=prep["limits"],segment_rms_cap_nm=spec["rms_cap_nm"],payload_kg=old["protocol"]["payload_kg"])
    seal=io.digest(plan)
    rows=[]
    for factors in PAIRS:
        plant=previous.Spring(*spec["selected"],*factors)
        for bias in BIASES_NM:
            controller=calibration.Controller(read_biased(plant.actual,bias),spec["selected"][1])
            hook=SimpleNamespace(nominal=controller.compensate,actual=plant.actual)
            run=enc.route.drain.loaded.timed.prior.mass_plant.movement(
                arm,arm,stock,first["start"],target,seg["goal_m"],16,design["inertia_kg_m2"],prep,
                mass=plan["payload_kg"],shoulder_spring=hook)
            gates,_=arc.advance(run,first["start"],target,plan["caps"],design["mass_kg"])
            if run["checks"]["completed"] and run["source_reference_sha256"]!=plan["reference_sha256"]:
                raise ValueError("Changed reference")
            motor=[r["command"]["applied_nm"][1] for r in run["trace"] if r["command"]]
            rms=math.sqrt(math.fsum(t*t for t in motor)/len(motor)) if motor else None
            rows.append(dict(factors=factors,bias_nm=bias,reading_counts=controller.reading_counts,
                             estimated_preload_nm=controller.compensate(0.),run=run,checks=gates,physical_pass=all(gates.values()),
                             endpoint_error_m=run["trace"][-1]["error_m"] if run["checks"]["completed"] else None,
                             shoulder_rms_nm=rms,segment_rms_pass=rms<=plan["segment_rms_cap_nm"] if rms is not None else None))
    return dict(schema="daedalus.annular-spring-bias.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),plan=plan,plan_sha256=seal,
                cases=rows,scope="Two new synthetic build factors on a reused arm, segment and achieved unassisted release. "
                "Bias added only to separate zero-angle observation before quantization; controller receives counts and "
                "nominal stiffness. Six sampled outcomes, no continuous bias bound, full-sequence or hardware verification.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
