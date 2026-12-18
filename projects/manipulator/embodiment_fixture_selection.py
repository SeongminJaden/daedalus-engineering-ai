"""Select a frozen panel arm from development-only replay, load and reference beam evidence."""
import json

from .embodiment_fixture_ik import DEVELOPMENT_IDS, MANIFEST_SHA256
from .embodiment_fixture_integral_stations import INTEGRAL_RULE_SHA256, frozen
from .embodiment_fixture_replay import LOAD_SHA256
from .embodiment_forward import FROZEN_SHA256, frozen_arms
from .embodiment_structure import forearm_screen
from .embodiment_task_family import digest

REPLAY_SHA256 = "3521d622b5a4941917d96a4d8312d7b9c118948159e39f20f451965a8d0ca30d"
RULE = dict(eligibility="Complete four development cases; every integrated task, path kinematic and both load "
            "screens must pass, plus the declared 100 N beam stress and displacement checks.",
            minimize_in_order=["forearm_mass_kg","worst_transfer_position_rms_m","design_sha256"])


def choose(options):
    return min((r for r in options if r["eligible"]),key=lambda r:tuple(
        r[k] for k in RULE["minimize_in_order"]),default=None)


def compare(role,choice,arm,development,load):
    design=choice["design_sha256"]
    rows=[r for r in development["cases"] if r["role"]==role]
    if len(rows)!=4 or {(r["task_id"],r["velocity_phase"]) for r in rows}!={(t,p) for t in DEVELOPMENT_IDS for p in (0.,.5)}:
        raise ValueError("Incomplete or duplicated development cells")
    paths={}
    load_peaks=[]
    paths_pass=True
    for task in load["tasks"]:
        if task["task_id"] in paths:
            raise ValueError("Duplicate load task")
        paths[task["task_id"]]=task["task_sha256"]
        matches=[d for d in task["designs"] if d["role"]==role]
        if len(matches)!=1 or matches[0]["design_sha256"]!=design:
            raise ValueError("Unmatched design in load evidence")
        path=matches[0]
        screens=path["load_screens"]
        if sorted(s["payload_kg"] for s in screens)!=[.5,.55]:
            raise ValueError("Missing or mixed payload cases")
        paths_pass &= path["kinematic_status"]=="pass" and path["status"]=="pass" and all(s["passes"] for s in screens)
        for s in screens:
            load_peaks.extend(dict(task_id=task["task_id"],payload_kg=s["payload_kg"],**j) for j in s["joints"])
    if set(paths)!=set(DEVELOPMENT_IDS) or any(r["design_sha256"]!=design or r["task_sha256"]!=paths[r["task_id"]] for r in rows):
        raise ValueError("Mixed task or design lineage")
    samples=[r["integrated"] for r in rows]
    passed=sum(r["passed_sampled_task"] for r in samples)
    end=[r["at_4s"] for r in samples if r["at_4s"] is not None]
    times=[r["criterion"]["first_confirmed_s"] for r in samples if r["criterion"]["first_confirmed_s"] is not None]
    beam=forearm_screen(arm,100.,1e6,5e-6)
    return dict(role=role,design_sha256=design,wall_mm=choice["wall_mm"],forearm_length_m=arm.link("forearm").length_m,
                forearm_mass_kg=arm.link("forearm").mass_kg(2700.),passed=passed,assigned=len(rows),
                eligible=passed==4 and paths_pass and beam["passes"],path_and_sampled_load_pass=paths_pass,
                worst_transfer_position_rms_m=max(r["transfer_position_rms_m"] for r in samples),
                worst_transfer_orientation_rms_rad=max(r["transfer_orientation_rms_rad"] for r in samples),
                maximum_confirmed_time_s=max(times,default=None),confirmations=len(times),terminal_observations=len(end),
                worst_terminal_position_m=max((r["position_norm_m"] for r in end),default=None),
                worst_terminal_orientation_rad=max((r["angle_rad"] for r in end),default=None),
                peak_closed_loop_requested_nm=max(max(r["peak_requested_nm"]) for r in samples),
                peak_sampled_inverse_dynamics=max(load_peaks,key=lambda j:abs(j["signed_torque_nm"])),
                reference_forearm_beam=beam,actual_path_forearm_root_stress_pa=None,
                actual_path_elastic_tcp_displacement_m=None,physical_test_evidence=None)


def study():
    development=frozen("embodiment-fixture-integral-stations-v1.json",REPLAY_SHA256)
    load=frozen("embodiment-fixture-load-v1.json",LOAD_SHA256)
    if (development["split"]!="development" or development["integrated_rule_sha256"]!=INTEGRAL_RULE_SHA256
            or load["split"]!="development" or load["manifest_sha256"]!=MANIFEST_SHA256):
        raise ValueError("Unexpected study protocol")
    options=[compare(role,choice,arm,development,load) for role,choice,arm in frozen_arms()]
    winner=choose(options)
    evaluation=dict(manifest_sha256=MANIFEST_SHA256,integrated_protocol_sha256=INTEGRAL_RULE_SHA256,
                    assessment="Evaluate the selected arm and frozen reference on every assigned task at both common "
                    "velocity origins. Retain failed/unassessed cases and report counts by task, origin and arm.",
                    required_ik="All 13 position/orientation knots at 1e-7 m/rad; original travel limits",
                    speed_limit_rad_s=2.,acceleration_limit_rad_s2=8.,payload_cases_kg=[.50,.55],
                    sampled_output_limits_nm=[10.]*6,load_subdivisions_per_segment=8,both_internal_knot_accelerations=True,
                    runtime="Both causal fits available, completed 4 s, no sampled joint travel violation or torque clipping",
                    dwell="At 48 Hz require 13 consecutive samples with tool position error <= 0.5 mm "
                    "and linear speed <= 1 mm/s in the 2 s hold.",
                    report=["signed terminal pose error","transfer position/orientation RMS","confirmation time","peak requested torque"],
                    structural_scope="The fixed-root 100 N local forearm test is separate from task-dependent loads.")
    lock=dict(selected_design_sha256=winner["design_sha256"] if winner else None,
              reference_design_sha256=next(r["design_sha256"] for r in options if r["role"]=="baseline"),
              selection_rule=RULE,evaluation=evaluation)
    return dict(schema="daedalus.fixture_selection.v1",split="development",replay_sha256=REPLAY_SHA256,
                load_sha256=LOAD_SHA256,arm_source_sha256=FROZEN_SHA256,criteria_and_design_sha256=digest(lock),
                status="selected" if winner else "no_eligible_design",selected_role=winner["role"] if winner else None,
                **lock,options=options)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
