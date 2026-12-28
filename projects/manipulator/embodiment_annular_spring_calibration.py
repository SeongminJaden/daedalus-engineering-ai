"""Single synthetic bench torque reading to calibrate preload before segmented indexing."""
import json
import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

from . import embodiment_annular_spring_replay as previous


SOURCE = ("embodiment-annular-spring-replay-v1.json",
          "e54d8f8e68348afa399a570d1b2ed53f85f78357404cf23e1fe90e89798d9d22")
RESOLUTION_NM = Decimal("0.01")


def read_at_zero(plant_torque):
    """Signed sensor output at q=0; nearest 0.01 N m, ties away from zero."""
    raw = Decimal(str(plant_torque(0.)))
    if not raw.is_finite():
        raise ValueError("Invalid calibration observation")
    return int((raw / RESOLUTION_NM).to_integral_value(rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Controller:
    reading_counts: int
    nominal_stiffness: float

    def __post_init__(self):
        if (type(self.reading_counts) is not int or not math.isfinite(self.nominal_stiffness)
                or self.nominal_stiffness <= 0):
            raise ValueError("Invalid observation or nominal stiffness")

    def compensate(self, angle):
        return float(self.reading_counts*RESOLUTION_NM) - self.nominal_stiffness*angle


def report(root=previous.io.ROOT):
    io,arc=previous.io,previous.arc
    old,spec,ring=[io.read(root,*ref) for ref in (SOURCE,previous.SOURCE,previous.returning.ARC)]
    if (old["sources"][previous.SOURCE[0]]!=previous.SOURCE[1] or old["sources"][previous.returning.ARC[0]]!=previous.returning.ARC[1]
            or old["selected"]!=spec["selected"] or old["protocol"]!=ring["plan"]):
        raise ValueError("Different controller or task protocol")
    name="145.462_mm"
    first=ring["cases"][name]
    segment=first["segments"][0]
    original=segment["run"]
    design=old["design"]
    if (old["start"]!=first["start"] or io.digest(old["start"])!=old["start_sha256"]
            or old["reference_sha256"]!=original["source_reference_sha256"] or old["goal_m"]!=segment["goal_m"]
            or not segment["endpoint"]["eligible"] or design!=spec["lineage"][name]["design"]):
        raise ValueError("Different achieved state, endpoint or design")
    previous.verify_control(old["cases"]["unassisted"]["run"], original)
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if design["arm_sha256"]!=geo.properties(arm)["design_sha256"] or prep["limits"]!=old["protocol"]["limits"]:
        raise ValueError("Plant or limits mismatch")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    target=original["trace"][-1]["reference_q_rad"]
    cases={}
    for label in ("P90_K90","P90_K110","P110_K90","P110_K110"):
        donor=old["cases"][label]
        control=donor["run"]
        enc.comparison.verify_trace(control,old["start"])
        if control["source_reference_sha256"]!=old["reference_sha256"]:
            raise ValueError("Different comparison reference")
        plant=previous.Spring(*spec["selected"],*donor["factors"])
        counts=read_at_zero(plant.actual)
        controller=Controller(counts,spec["selected"][1])
        # Servo calls only the sensor-derived controller function; plant callback is bound separately.
        hook=SimpleNamespace(nominal=controller.compensate,actual=plant.actual)
        r=enc.route.drain.loaded.timed.prior.mass_plant.movement(
            arm,arm,stock,old["start"],target,old["goal_m"],16,design["inertia_kg_m2"],prep,
            mass=old["protocol"]["payload_kg"],shoulder_spring=hook)
        gates,_=arc.advance(r,old["start"],target,old["protocol"]["caps"],design["mass_kg"])
        if r["checks"]["completed"] and r["source_reference_sha256"]!=old["reference_sha256"]:
            raise ValueError("Changed joint reference")
        motor=[row["command"]["applied_nm"][1] for row in r["trace"] if row["command"] is not None]
        rms=math.sqrt(math.fsum(t*t for t in motor)/len(motor)) if motor else None
        cases[label]=dict(reading_counts=counts,estimated_preload_nm=controller.compensate(0.),
                         simulated_factors=donor["factors"],prior_trace_sha256=control["trace_sha256"],
                         prior_checks=donor["original_gates"],prior_error_m=donor["endpoint_error_m"],
                         prior_rms_nm=donor["shoulder_rms_nm"],run=r,checks=gates,passed=all(gates.values()),
                         endpoint_error_m=r["trace"][-1]["error_m"] if r["checks"]["completed"] else None,
                         shoulder_rms_nm=rms,within_segment_rms_budget=rms<=spec["rms_cap_nm"] if rms is not None else None)
    return dict(schema="daedalus.annular-spring-calibration.v1",sources=dict([SOURCE,previous.SOURCE,previous.returning.ARC,
                src.parent.PREP,arms.loaded.source.AK70]),design=design,start_sha256=old["start_sha256"],goal_m=old["goal_m"],
                reference_sha256=old["reference_sha256"],policy="Measured preload minus nominal stiffness times current angle.",
                observation=dict(angle_rad=0.,resolution_nm=float(RESOLUTION_NM),rounding="nearest; ties away from zero"),
                nominal_stiffness_nm_per_rad=spec["selected"][1],cases=cases,
                scope="Synthetic spring-only bench reading obtained separately at known zero angle. No pose change or reset "
                      "of the archived task handoff. Four reused plant corners, same first 16-tick segment. No sensor bias, "
                      "noise beyond quantization, identified stiffness, six-second duty, or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
