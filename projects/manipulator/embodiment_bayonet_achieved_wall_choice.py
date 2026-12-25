"""Choose among two wall/protocol combinations for raw and governed contact requirements."""
import json

import numpy as np
from . import embodiment_bayonet_wall_achieved_contact as achieved

contact, source = achieved.contact, achieved.source
SHA = "22b8c2fc162a6185ab861bcca42c1ae4d503ad9e0817860899edc3256b19ba39"
ARCHIVE = achieved.ARCHIVE.with_name("embodiment-bayonet-achieved-wall-choice-v1.json")
REQUIREMENTS = {"nominal_only":(("nominal","raw"),),
                "nominal_and_raw_overload":(("nominal","raw"),("overload","raw")),
                "nominal_and_governed_overload":(("nominal","raw"),("overload","adaptive"))}


def choose(designs, requirements):
    statuses = {}
    for wall, design in designs.items():
        results = [design["cases"].get(case,{}).get(kind+"_eligible") for case,kind in requirements]
        statuses[wall] = "failed" if False in results else "unassessed" if None in results else "passed"
    eligible = [wall for wall,status in statuses.items() if status=="passed"]
    return dict(statuses=statuses,selected=min(eligible,key=lambda wall:(designs[wall]["forearm_mass_kg"],wall),default=None))


def record(run,request,ceiling,stress,disp,cad,protocol,limits):
    trace = run["trace"]
    if source.digest(trace)!=run["trace_sha256"]:
        raise ValueError("Contact trace digest mismatch")
    safe = len(trace)==301 and run["status"]=="completed" and not run["tripped"] and run["peak_sampled_force_n"]<=protocol["contact_limit_n"]
    raw = safe and all(abs(r["force_n"]-request)<=protocol["tracking_tolerance_n"] for r in trace[-51:])
    decision = contact.decision(dict(run,raw_pass=raw),stress,disp,cad,limits)
    return dict(request_n=request,ceiling_n=ceiling,raw_force_pass=raw,adaptive_force_pass=run["adaptive_target_pass"],
                trace_sha256=run["trace_sha256"],peak_force_n=run["peak_sampled_force_n"],terminal_force_n=run["terminal_force_n"],
                peak_requested_nm=run["requested_peak_nm"],peak_stress_pa=stress,peak_deflection_m=disp,
                minimum_gap_mm=min(p["distance_mm"] for s in cad for p in s["pairs"]),**decision)


def audit():
    pin = source.radial.previous.pinned
    thick = pin(achieved.ARCHIVE,SHA)
    masses = pin(contact.demand.ARCHIVE,contact.SHA)
    structure = pin(contact.beam.ARCHIVE,contact.demand.SHA)
    grid = pin(contact.timegrid.ARCHIVE,contact.beam.SHA)
    prior = contact.timegrid.parent.touch
    released = pin(prior.ARCHIVE,contact.timegrid.parent.drift.SHA)
    protocol = pin(prior.parent.control.ARCHIVE,prior.parent.CONTROL_SHA)
    case = released["case"]
    identity = grid["identity"]
    state = case["state"]
    if (thick["status"]!="evaluated" or thick["protocol_sha256"]!=prior.parent.CONTROL_SHA
            or structure["trace_sha256"]!=grid["refined"]["trace_sha256"] or case["state_sha256"]!=source.digest(state)
            or grid["state_sha256"]!=case["state_sha256"] or identity!=released["identity"] or identity!=structure["identity"]
            or any(d["task_sha256"]!=thick["task_sha256"] for d in (structure,grid,released,masses))
            or structure["limits"]!=thick["limits"] or masses["limits"]!=thick["limits"]
            or any(thick["identity"][k]!=identity[k] for k in ("drive","inertia_kg_m2"))
            or case["plane_m"]!=thick["plane_m"] or case["normal_world"]!=thick["normal_world"]
            or [thick["control_hz"],thick["plant_hz"]]!=[1000,2000]):
        raise ValueError("Incompatible task, trace, release, drive, clock or limits")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if (props["design_sha256"]!=identity["arm_sha256"] or any(masses["cases"][w]["design_sha256"]!=i["arm_sha256"]
            for w,i in (("3.5",identity),("4.0",thick["identity"])))):
        raise ValueError("Wall identity mismatch")
    designs = {}
    for w,model,release_sha,hold_sha in (("3.5",identity,case["state_sha256"],case["hold_trace_sha256"]),
                                         ("4.0",thick["identity"],thick["state_sha256"],thick["hold_trace_sha256"])):
        designs[w]=dict(design_sha256=model["arm_sha256"],state_sha256=release_sha,hold_trace_sha256=hold_sha,
                        forearm_mass_kg=masses["cases"][w]["forearm_mass_kg"],cases={})
    nominal = None
    for label in ("nominal","overload"):
        existing = thick["cases"][label]
        req = case["conditions"][label]["run"]["request_n"]
        ceiling = min(req,protocol["reference_limit_fraction"]*protocol["contact_limit_n"])
        if existing["request_n"]!=req or existing["ceiling_n"]!=ceiling:
            raise ValueError("Unequal force requests")
        fixed=record(existing["run"],req,ceiling,existing["stress_pa"],existing["displacement_m"],existing["cad"],protocol,thick["limits"])
        if any(fixed[k]!=v for k,v in existing["decision"].items()):
            raise ValueError("4 mm decision disagrees with archive")
        designs["4.0"]["cases"][label]=fixed
        if label=="overload":
            run=grid["refined"]
            stress=structure["stress_witness"]["stress_pa"]
            disp=structure["deflection_witness"]["tip_displacement_m"]
            cad=structure["cad"]
        else:
            run=contact.timegrid.replay(arm,case,identity,protocol,ceiling,2)
            # The inherited overload helper uses a constant 2 N raw score. Recompute for this request below.
            run.pop("raw_pass")
            loads=contact.assess_structure(arm,identity,run,np.array(case["normal_world"]),props)
            stress=max(x["stress_pa"] for x in loads)
            disp=max(x["tip_displacement_m"] for x in loads)
            measure=prior.transition.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            cad=[measure(run["trace"][t]) for t in (0,75,150,225,300) if t<len(run["trace"])]
            nominal=dict(run=run,beam_sha256=source.digest(loads),cad=cad)
        if any(run["trace"][0][k]!=state[k] for k in ("q_rad","qd_rad_s")):
            raise ValueError("3.5 mm release state mismatch")
        designs["3.5"]["cases"][label]=record(run,req,ceiling,stress,disp,cad,protocol,thick["limits"])
    return dict(schema="daedalus.bayonet_achieved_wall_choice.v1",sources=[SHA,contact.SHA,contact.demand.SHA,
                contact.beam.SHA,contact.timegrid.parent.drift.SHA,prior.parent.CONTROL_SHA],task_sha256=thick["task_sha256"],
                limits=thick["limits"],designs=designs,new_thin_nominal=nominal,requirements=REQUIREMENTS,
                decisions={k:choose(designs,req) for k,req in REQUIREMENTS.items()})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
