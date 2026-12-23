"""Compare archived shoulder demand with two integrated 48 V actuator output references.

Peak torque is sampled. Peak joint speed is analytic for each archived rest-to-rest
quintic. The two scalar comparisons need not occur at the same instant. Assuming
direct alignment with joint 2 solely for this output-side comparison, no extra ratio
is applied. Installed torque-speed envelope, duty, thermal behavior, mass and fit are
unassessed. The published rated speeds describe rated conditions, not absolute limits.
"""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from drivetrain import sourced
from . import embodiment_demo_pose_midwall as mid

wall=mid.wall
PARENT="embodiment-demo-pose-midwall-v1.json"
SHA="c4ab8573fec96a1f19a08a4760a63cf4df67969c6d375151284f488e0dc4f6a0"
CATALOG_SHA="9420d16af174dc777eaf213803fbd32fcaab99167121e097fae4f91e5f28de1b"
AUDIT="development-shoulder-actuator-audit.md"
AUDIT_SHA="d95f4d63f6eadacbee8f351a7ce577b979c36191054e57ee523309adf6aedfa9"
IDS=("cubemars_ak10_9_v2_kv60","cubemars_ak80_64_kv80")


def compare(demand,reference):
    if demand is None or reference is None:
        return None
    return dict(demand_fraction=demand/reference,at_or_below_reference=demand<=reference)


def study():
    directory=wall.base.tracking.parent.source.DATA
    for path,digest in ((Path(sourced.__file__),CATALOG_SHA),(directory/AUDIT,AUDIT_SHA)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed actuator source")
    parent=wall.payload.load(PARENT,SHA)
    schedule=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    controls=wall.payload.load(mid.SOURCE,mid.SHA)
    parts={}
    for pid in IDS:
        motor=sourced.sourced_motor(pid)
        motor.check_provenance()
        fields=("nominal_torque_nm","peak_torque_nm","nominal_speed_rad_s")
        parts[pid]=dict(part_number=motor.part_number,bus_voltage_v=motor.bus_voltage_v,
                        peak_condition=motor.peak_torque_condition,**{k:getattr(motor,k) for k in fields},
                        sources=[asdict(v) for v in motor.value_sources if v.field in fields],
                        documents=[asdict(d) for d in motor.documents])
    cases=[]
    designs={c["design_sha256"]:c for c in controls["cases"]+parent["new_designs"]}
    for group in parent["comparisons"]:
        pose=next(c for c in schedule["cases"] if c["change_m"]==group["change_m"])
        for candidate in group["candidates"]:
            design=designs[candidate["design_sha256"]]
            if design["source_joint_records_sha256"]!=wall.demo._digest(pose["records"]):
                raise ValueError("Mismatched schedule")
            metric=design["by_mass_kg"][str(group["payload_kg"])]
            if metric["trace_sha256"]!=candidate["trace_sha256"]:
                raise ValueError("Mismatched demand trace")
            speed=torque=None
            if candidate["objective_values"] is not None:
                options=[]
                for i,(a,b) in enumerate(zip(pose["records"],pose["records"][1:])):
                    t0,t1=[k["t_s"] for k in schedule["knots"][i:i+2]]
                    options.append(dict(interval=i,time_s=(t0+t1)/2,
                                        abs_rad_s=b["preceding_interval"]["peak_abs_speed_rad_s"][1]))
                speed=max(options,key=lambda w:w["abs_rad_s"])
                w=metric["peaks"]["shoulder_abs_nm"]
                torque=dict(interval=w["interval"],time_s=w["time_s"],signed_nm=w["shoulder_signed_nm"])
            ratings={}
            for pid,part in parts.items():
                demand=abs(torque["signed_nm"]) if torque else None
                ratings[pid]=dict(peak_vs_rated_torque=compare(demand,part["nominal_torque_nm"]),
                                  peak_vs_published_peak_torque=compare(demand,part["peak_torque_nm"]),
                                  speed_vs_rated_speed=compare(speed["abs_rad_s"] if speed else None,part["nominal_speed_rad_s"]),
                                  installed_torque_speed_feasibility=None,thermal_duty_feasibility=None)
            cases.append(dict(change_m=group["change_m"],payload_kg=group["payload_kg"],wall_mm=design["wall_mm"],
                              design_sha256=candidate["design_sha256"],trace_sha256=metric["trace_sha256"],
                              shoulder_speed_witness=speed,shoulder_torque_witness=torque,comparisons=ratings))
    return dict(schema="daedalus.demo_pose_drive.v1",scope=__doc__,joint="j2_shoulder",split=parent["split"],
                demo_id=parent["demo_id"],knots_sha256=parent["knots_sha256"],parts=parts,cases=cases,
                sources={PARENT:SHA,**parent["sources"],"drivetrain/sourced.py":CATALOG_SHA,AUDIT:AUDIT_SHA})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
