"""One half-second nominal-compensation replay on the achieved long-arm station release."""
import itertools
import json
import math
from dataclasses import dataclass

from . import embodiment_annular_return as returning


io, arc = returning.io, returning.arc
SOURCE = ("embodiment-annular-spring-v1.json",
          "553515460b45c5d7164629ac05b78dc66b288f07190b02a91736520be3d54601")


@dataclass(frozen=True)
class Spring:
    preload: float
    stiffness: float
    preload_factor: float
    stiffness_factor: float

    def nominal(self, angle):
        return self.preload-self.stiffness*angle

    def actual(self, angle):
        return self.preload*self.preload_factor-self.stiffness*self.stiffness_factor*angle


def verify_control(run, archived):
    if io.encode(run) != io.encode(archived):
        raise ValueError("Unassisted replay differs from archived run")


def report(root=io.ROOT):
    spec=io.read(root,*SOURCE)
    old=io.read(root,*returning.ARC)
    p=old["plan"]
    if spec["sources"][returning.ARC[0]]!=returning.ARC[1] or spec["angle_datum_rad"]!=0:
        raise ValueError("Incompatible spring or arc")
    arm_id="145.462_mm"
    first=old["cases"][arm_id]
    segment=first["segments"][0]
    reference=segment["run"]
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design=spec["lineage"][arm_id]["design"]
    if (design["arm_sha256"]!=geo.properties(arm)["design_sha256"] or reference["trace_sha256"]!=spec["lineage"][arm_id]["trace_ids"][0]
            or not segment["endpoint"]["eligible"] or prep["limits"]!=p["limits"]):
        raise ValueError("Unqualified design or endpoint")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    move=enc.route.drain.loaded.timed.prior.mass_plant.movement
    selected=spec["selected"]
    cases={}
    for label,factors in [("unassisted",None),("nominal",(1.,1.))]+[
            (f"P{int(100*ps)}_K{int(100*ks)}",(ps,ks)) for ps,ks in itertools.product(
                (1-spec["preload_tolerance"],1+spec["preload_tolerance"]),
                (1-spec["stiffness_tolerance"],1+spec["stiffness_tolerance"]))]:
        spring=Spring(*selected,*factors) if factors is not None else None
        target=reference["trace"][-1]["reference_q_rad"]
        run=move(arm,arm,stock,first["start"],target,segment["goal_m"],16,design["inertia_kg_m2"],prep,
                 mass=p["payload_kg"],shoulder_spring=spring)
        if spring is None:
            verify_control(run,reference)
        gates,_=arc.advance(run,first["start"],target,p["caps"],design["mass_kg"])
        if run["checks"]["completed"] and run["source_reference_sha256"]!=reference["source_reference_sha256"]:
            raise ValueError("Different reference")
        samples=run["trace"]
        commands=[row["command"]["applied_nm"][1] for row in samples if row["command"] is not None]
        rms=math.sqrt(math.fsum(t*t for t in commands)/len(commands))
        angles=[row["q_rad"][1] for row in samples]
        assist=[spring.actual(q) for q in angles] if spring else [0.]
        cases[label]=dict(factors=factors,run=run,original_gates=gates,physical_pass=all(gates.values()),
                         shoulder_rms_nm=rms,segment_rms_within_screen_budget=rms<=spec["rms_cap_nm"],
                         sampled_assist_range_nm=[min(assist),max(assist)],endpoint_error_m=samples[-1]["error_m"])
    return dict(schema="daedalus.annular-spring-replay.v1",sources=dict([SOURCE,returning.ARC,src.parent.PREP,arms.loaded.source.AK70]),
                design=design,start=first["start"],start_sha256=io.digest(first["start"]),goal_m=segment["goal_m"],
                reference_sha256=reference["source_reference_sha256"],selected=selected,protocol=p,cases=cases,
                scope="Ideal massless spring introduced at achieved unassisted station release, no impulse or recommissioning. "
                      "Controller subtracts nominal assistance before motor clipping at 32 Hz. Plant adds actual spring torque "
                      "at each midpoint acceleration evaluation at 256 Hz. Beam uses net joint torque. Four independent "
                      "preload/stiffness corner runs are samples, not a dynamic interval certificate. Segment RMS does not "
                      "establish six-second duty. Hardware mounting, thermal behavior and successor knots unassessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
