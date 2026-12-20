"""Tracked plant-only rigid bracket addition under the frozen raw riser control policy."""
import json
import numpy as np

from . import embodiment_riser_bracket_forward as adapter

PARENT = "embodiment-riser-bracket-forward-v1.json"
PARENT_SHA = "38a18265b2581fe8df1530236b0ce209f9469614d8bd7c7117ecd46d13979697"


def metrics(case):
    trial = case["trial"]
    run = trial["run"]
    rigid = trial["rigid"]
    limit = case["limits"]["tracking_cap_m"]
    return dict(completed=rigid["completed"], status=run["status"], transfer_rms_m=rigid["transfer_rms_m"],
                tracking_margin_m=limit-rigid["transfer_rms_m"] if rigid["completed"] else None,
                clip_count=rigid["clip_count"], peak_requested_nm=run["peak_requested_nm"],
                dwell_pass=rigid["dwell_pass"], criterion=run["criterion"], endpoint=run["at_4s"],
                fitted_mass_kg=(run["fit"] or {}).get("mass_kg"), travel=case["minimum_substep_start_stop_margin"],
                sampled_legacy_displacement_m=case["score"]["peak_displacement_m"], updates=run["updates"])


def study(*, observe_structure=None, torque_addition=None, early_payload_fit=None, physical_wall_mm=None):
    sampled = adapter.prior.gravity.attachment.sampled
    fb = sampled.feedback
    fixture = fb.runner.fixture
    verified = fixture.load(PARENT,PARENT_SHA)
    if not verified["prescribed_peak_parity"]:
        raise ValueError("Forward adapter verification missing")
    old = fixture.load(sampled.PARENT, sampled.PARENT_SHA)
    props = fixture.load(adapter.prior.gravity.PARENT,adapter.prior.gravity.PARENT_SHA)
    bracket = props["cases"]["nominal"]
    calls = 0
    def plant_only(plant, q, v):
        nonlocal calls
        calls += 1
        return adapter.bracket_terms(plant,q,v,bracket)
    poses, final = [], []
    def capture(tick,q):
        if tick != len(poses):
            raise ValueError("Discontinuous tracked pose history")
        poses.append(list(q))
    live = fb.study(plant_addition=plant_only, torque_addition=torque_addition, early_payload_fit=early_payload_fit, physical_wall_mm=physical_wall_mm, observe_pose=capture, observe_structure=observe_structure,
                    observe_final_pose=lambda tick,q:final.append((tick,q)))
    last, = final
    capture(*last)
    expected_condition=old["condition"] if physical_wall_mm is None else dict(old["condition"],physical_wall_mm=physical_wall_mm)
    if live["condition"] != expected_condition:
        raise ValueError("Unexpected physical contrast")
    if physical_wall_mm is not None:
        arm=fb.loads.prior.ep.peak.beam.section_arm(next(a for r,_,a in fb.runner.cmds.qualification.frozen_arms() if r=="candidate"),
                                                   (80,100,physical_wall_mm))
        expected_mass=arm.link("forearm").mass_kg(adapter.prior.DENSITY)
        if live["trial"]["forearm_mass_kg"] != expected_mass:
            raise ValueError("Actual beam mass differs from requested plant")
    for key in ("limits","command","raw_spline_sha256","parent_sha256","task_sha256","v12_sha256","branch"):
        if live[key] != old[key]:
            raise ValueError("Frozen condition or reference changed")
    if calls != 4*(len(poses)-1):
        raise ValueError("Expected four bracket-on-plant evaluations per completed RK4 substep")
    start=fixture.load(fb.loads.PARENT,old["raw_spline_sha256"])["q_rad"][0]
    if not np.array_equal(start,poses[0]):
        raise ValueError("Initial pose differs from frozen reference")
    baseline, augmented = metrics(old), metrics(live)
    loads=fixture.load(fb.PARENT,old["parent_sha256"])
    augmented["minimum_requested_torque_margin_nm"]=float(np.min(
        np.subtract(loads["output_torque_limits_nm"],augmented["peak_requested_nm"])))
    baseline["minimum_requested_torque_margin_nm"]=float(np.min(
        np.subtract(loads["output_torque_limits_nm"],baseline["peak_requested_nm"])))
    checks=dict(completed=augmented["completed"], tracking=augmented["tracking_margin_m"] is not None and
                augmented["tracking_margin_m"]>=0, actuator=augmented["completed"] and augmented["clip_count"]==0,
                travel=augmented["completed"] and augmented["travel"]["rad"]>=0, dwell=augmented["dwell_pass"])
    return dict(schema="daedalus.riser_bracket_tracking.v1", use="exploratory_reuse", adapter_sha256=PARENT_SHA,
                baseline_sha256=sampled.PARENT_SHA, raw_spline_sha256=old["raw_spline_sha256"], condition=live["condition"],
                bracket_kg=bracket["mass_kg"], physical_payload_kg=loads["physical_payload_kg"], limits=old["limits"],
                control_hz=96, plant_hz=192, initial_q_rad=poses[0], initial_velocity_rad_s=[0.]*len(poses[0]),
                pose_count=len(poses), pose_sha256=fixture.digest(poses), rk4_bracket_calls=calls,
                baseline=baseline, augmented=augmented, rigid_checks=checks,
                rigid_failures=[name for name,passed in checks.items() if not passed],
                legacy_screen_failure_reasons=live["failure_reasons"],
                augmented_structure_status="unassessed_missing_direct_bracket_wrench",
                scope=("Plant and torque model include the bracket; predictor and estimator omit it." if torque_addition is not None else
                      "Only plant RK4 accelerations include the rigid bracket. The predictor, controller, estimator, "
                      "initial state, payload and reference remain frozen. Sampled legacy displacement uses the "
                      "changed trajectory but omits the bracket's direct load on the forearm."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
