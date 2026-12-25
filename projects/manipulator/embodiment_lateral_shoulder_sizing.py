"""Output-side fixed-motion shoulder sizing across the six verified lateral wall conditions."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from drivetrain import sourced
from . import embodiment_lateral_wall_tolerance as prior
from . import embodiment_demo_pose_drive as drive

TOL_SHA="5a7954ae74e6f443c7196b5482fe9ae518c12fc10511ee278096d89c16ad417c"
TOL=prior.source.ARCHIVE.with_name("embodiment-lateral-wall-tolerance-v1.json")
physics=prior.source.settled.physics


def references():
    if hashlib.sha256(Path(sourced.__file__).read_bytes()).hexdigest()!=drive.CATALOG_SHA:
        raise ValueError("Catalog source changed")
    parts={}
    for pid in drive.IDS:
        m=sourced.sourced_motor(pid)
        m.check_provenance()
        parts[pid]=dict(part=m.part_number,mass_kg=m.mass_kg,nominal_torque_nm=m.nominal_torque_nm,
                        peak_torque_nm=m.peak_torque_nm,nominal_speed_rad_s=m.nominal_speed_rad_s,
                        ratio=m.gear_ratio,rotor_inertia_kg_m2=m.rotor_inertia_kg_m2,
                        ideal_output_rotor_inertia_kg_m2=m.rotor_inertia_kg_m2*m.gear_ratio**2,
                        bus_voltage_v=m.bus_voltage_v,documents=[asdict(x) for x in m.documents],
                        evidence=[asdict(x) for x in m.value_sources if x.field in {"mass_kg","gear_ratio","rotor_inertia_kg_m2",
                                                                                   "nominal_torque_nm","peak_torque_nm","nominal_speed_rad_s"}])
    return parts


def fit_motion(samples,part,mass,cap):
    combined=mass+part["mass_kg"]
    inertia=part["ideal_output_rotor_inertia_kg_m2"]
    witnesses=[dict(s,estimated_output_nm=s["load_nm"]+inertia*s["acceleration_rad_s2"]) for s in samples]
    torque=max(witnesses,key=lambda s:abs(s["estimated_output_nm"]))
    speed=max(witnesses,key=lambda s:abs(s["speed_rad_s"]))
    torque_fraction=drive.compare(abs(torque["estimated_output_nm"]),part["nominal_torque_nm"])
    speed_fraction=drive.compare(abs(speed["speed_rad_s"]),part["nominal_speed_rad_s"])
    checks=dict(mass=combined<=cap if cap is not None else None,
                torque=torque_fraction["at_or_below_reference"] if torque_fraction else None,
                speed=speed_fraction["at_or_below_reference"] if speed_fraction else None)
    status="exceeds_scalar" if False in checks.values() else "unknown" if None in checks.values() else "within_sampled_scalars"
    return dict(combined_forearm_and_drive_kg=combined,checks=checks,status=status,torque_witness=torque,
                speed_witness=speed,torque_fraction=torque_fraction,speed_fraction=speed_fraction,
                thermal_duty=None,installed_torque_speed_envelope=None,installed_closed_loop=None)


def reconstruct(arm,state,ik,goal,archived,limits):
    knots=[state["reference_q_rad"],ik["retarget_q_rad"]]
    refs=[dict(time_s=i/32,reference_q_rad=physics.loaded.reference(knots,[16],i)[0].tolist()) for i in range(17)]
    if prior.source.digest(refs)!=archived["references_sha256"]:
        raise ValueError("Mismatched joint schedule")
    sim,_=physics.loaded.phase(arm,np.array(state["q_rad"]),np.array(state["qd_rad_s"]),knots,[16],goal,refs,limits)
    trace=sim["trace"]
    if prior.source.digest(trace)!=archived["trace_sha256"] or len(trace)!=17 or not sim["completed"] or sim["clipped_commands"]:
        raise ValueError("Demand reconstruction differs from archived unmodified plant")
    joint,=[i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    samples=[]
    previous=None
    for row in trace:
        current=row["command"]["applied_nm"] if row["command"] else None
        for side,tau in (("incoming",previous),("outgoing",current)):
            if tau is None:
                continue
            accel=physics.loaded.solve(arm,np.array(row["q_rad"]),np.array(row["qd_rad_s"]),np.array(tau),2700.)
            samples.append(dict(tick=row["tick"],side=side,load_nm=tau[joint],speed_rad_s=row["qd_rad_s"][joint],
                                acceleration_rad_s2=float(accel[joint])))
        previous=current
    return samples


def audit(mass_cap_kg=None):
    if mass_cap_kg is not None and (not math.isfinite(mass_cap_kg) or mass_cap_kg<0):
        raise ValueError("Invalid combined mass cap")
    pin=prior.source.radial.previous.pinned
    tol=pin(TOL,TOL_SHA)
    src=pin(prior.source.ARCHIVE.with_name("embodiment-radial-lateral-adaptation-v1.json"),prior.choice.PINS["radial-lateral-adaptation"])
    if tol["model_sha256"]!=src["adapted_model_sha256"] or tol["task"]!=src["heldout_task"]:
        raise ValueError("Unpaired task or policy")
    parts=references()
    donor=prior.source.radial.bc._changed_forearm_length(prior.source.radial.bc.build_arm(),-.02)
    cases=[]
    for gauge,group in tol["cases"].items():
        nominal=src["evaluation"][gauge]["sites"][0]["adapted"]
        for row in group["rows"]:
            r=nominal if row.get("reused_nominal") else row["run"]
            arm=prior.source.transfer.wall.section_arm(donor,(40,80,row["wall_mm"]))
            if (prior.source.transfer.wall.properties(arm)!=row["properties"] or r["decision"]!=nominal["decision"]
                    or r["status"]!="passed" or any(r["run"]["start"][k]!=v for k,v in group["start"].items())
                    or r["goal_m"]!=src["heldout_task"]["independent_sites_m"][0]):
                raise ValueError("Changed geometry or conditional run")
            samples=reconstruct(arm,group["start"],r["ik"],r["goal_m"],r["run"],src["limits"])
            cases.append(dict(nominal_wall_mm=gauge,wall_mm=row["wall_mm"],design_sha256=row["properties"]["design_sha256"],
                              source_trace_sha256=r["run"]["trace_sha256"],samples=samples,parts={
                                pid:fit_motion(samples,p,row["metrics"]["mass_kg"],mass_cap_kg) for pid,p in parts.items()}))
    return dict(schema="daedalus.lateral_shoulder_sizing.v1",sources={TOL.name:TOL_SHA,"drivetrain/sourced.py":drive.CATALOG_SHA,
                "embodiment-radial-lateral-adaptation-v1.json":prior.choice.PINS["radial-lateral-adaptation"]},mass_cap_kg=mass_cap_kg,
                parts=parts,cases=cases,task=tol["task"],evaluated_site=0,model_sha256=tol["model_sha256"],
                off_axis_motion=None,scope="Ideal rotor inertia on fixed archived motion, separate 48 V rated scalar references")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mass-cap-kg",type=float)
    print(json.dumps(audit(**vars(p.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
