"""Compare two ideal rotor models after matched commissioning and one frozen-policy task."""
import argparse
import json
import math

from . import embodiment_lateral_rotor_commission as commission

transfer = commission.transfer
source = commission.source
AK10 = "cubemars_ak10_9_v2_kv60"
AK80 = transfer.controller.PART
PARENT = "embodiment-lateral-rotor-commission-v1.json"
SHA = "d5043a498e85bd917a05fb16a1092525ebdf0aef3116965ad638b6557fa74c9e"
OBJECTIVES = ("combined_mass_kg","peak_shoulder_nm","task_error_m")


def summarize(episode, part, mass, shoulder, cap):
    task = episode["task"]
    phases = [p for p in (episode["movement"],episode["hold"],task["run"]) if p is not None]
    rows = [r for p in phases for r in p["trace"]]
    torque = max(abs(r["command"]["requested_nm"][shoulder]) for r in rows if r["command"])
    speed = max(abs(r["qd_rad_s"][shoulder]) for r in rows)
    combined = mass + part["mass_kg"]
    complete = episode["released"] and task["run"] is not None and task["run"]["checks"]["completed"]
    failure = not episode["released"] or task["status"] in ("failed","ik_failed","abstained","blocked_commissioning")
    checks = dict(release=episode["released"],task=task["run"]["passed"] if task["run"] else None,
                  mass=combined<=cap if cap is not None else None,
                  torque=torque<=part["nominal_torque_nm"] if part["nominal_torque_nm"] is not None else None,
                  speed=speed<=part["nominal_speed_rad_s"] if part["nominal_speed_rad_s"] is not None else None)
    status = "ineligible" if failure or False in checks.values() else "unknown" if not complete or None in checks.values() else "eligible"
    return dict(status=status,checks=checks,combined_mass_kg=combined,peak_shoulder_nm=torque,peak_shoulder_speed_rad_s=speed,
                task_error_m=task["run"]["terminal_error_m"] if task["run"] else None,task_status=task["status"],
                completed_all_phases=complete,observed_peak_stress_pa=max(p["stress_pa"] for p in phases),
                observed_min_gap_mm=min(p["min_gap_mm"] for p in phases),phase_trace_sha256=[p["trace_sha256"] for p in phases])


def frontier(rows):
    eligible = {k:r for k,r in rows.items() if r["status"]=="eligible"}
    def dominates(a,b):
        return all(a[k]<=b[k] for k in OBJECTIVES) and any(a[k]<b[k] for k in OBJECTIVES)
    return sorted(k for k,r in eligible.items() if not any(dominates(other,r) for other in eligible.values()))


def audit(mass_cap_kg=1.30):
    if mass_cap_kg is not None and (not math.isfinite(mass_cap_kg) or mass_cap_kg<0):
        raise ValueError("Invalid mass limit")
    pin = source.radial.previous.pinned
    control = pin(source.ARCHIVE.with_name(PARENT),SHA)
    if control["sources"] != commission.PINS:
        raise ValueError("Changed commissioning parents")
    prep, settled, task = [pin(source.ARCHIVE.with_name(n),s) for n,s in commission.PINS.items()]
    c = prep["cases"]["short"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    parts = transfer.prior.sizing.references()
    start = dict(q_rad=c["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=c["start_q_rad"])
    model_name = "embodiment-radial-lateral-adaptation-v1.json"
    model = pin(source.ARCHIVE.with_name(model_name),task["sources"][model_name])["adapted_model"]
    base = pin(source.radial.ARCHIVE,source.RADIAL_SHA)["model"]
    if (control["design_sha256"]!=props["design_sha256"] or c["design_sha256"]!=props["design_sha256"]
            or control["limits"]!=prep["limits"] or tuple(control["goal_m"])!=transfer.GOAL_M
            or source.digest(model)!=control["policy_sha256"] or source.digest(base)!=model["base_sha256"]
            or control["inertia_kg_m2"]!=parts[AK80]["ideal_output_rotor_inertia_kg_m2"]
            or any(control["movement"]["trace"][0][k]!=v for k,v in start.items())):
        raise ValueError("Incompatible rotor, policy, design, task or initial state")
    inertia = parts[AK10]["ideal_output_rotor_inertia_kg_m2"]
    measure = transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    state = start
    motion = commission.phase(arm,measure,state,c["target_q_rad"],c["target_tcp_m"],64,inertia,prep)
    hold = None
    released = False
    if motion["checks"]["completed"] and motion["source_reference_sha256"]!=control["movement"]["source_reference_sha256"]:
        raise ValueError("Unmatched preparation schedule")
    if all(motion["checks"][k] for k in commission.MOTION_GATES):
        state = {k:motion["trace"][-1][k] for k in commission.STATE}
        hold = commission.phase(arm,measure,state,c["target_q_rad"],c["target_tcp_m"],16,inertia,prep)
        if hold["checks"]["completed"] and hold["source_reference_sha256"]!=settled["cases"]["short"]["hold"]["references_sha256"]:
            raise ValueError("Unmatched hold schedule")
        released = all(hold["checks"].values())
        state = {k:hold["trace"][-1][k] for k in commission.STATE}
    outcome = commission.task_after_release(released,arm,state,control["goal_m"],prep["limits"],model,base,inertia,measure)
    candidate = dict(movement=motion,hold=hold,released=released,task=outcome)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    rows = {k:summarize(ep,parts[k],props["beam"]["mass_kg"],shoulder,mass_cap_kg) for k,ep in ((AK10,candidate),(AK80,control))}
    return dict(schema="daedalus.lateral_commissioned_drive_choice.v1",control_source={PARENT:SHA},
                catalogue_sha256=transfer.prior.sizing.drive.CATALOG_SHA,design_sha256=control["design_sha256"],
                policy_sha256=control["policy_sha256"],goal_m=control["goal_m"],start_sha256=source.digest(start),
                mass_cap_kg=mass_cap_kg,objectives=list(OBJECTIVES),rows=rows,frontier=frontier(rows),
                installed_hardware_selection=None,candidate=candidate)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mass-cap-kg",type=float,default=1.30)
    print(json.dumps(audit(**vars(parser.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
