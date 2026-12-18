"""Evidence audit of the two best development assignments, without a new simulation."""
import json
import math

from .embodiment_fixture_baseline_hold import CANDIDATE_HOLD_SHA
from .embodiment_fixture_refit_blend import FIRST_SHA, SECOND_SHA
from .embodiment_fixture_station_selection import MATRIX_SHA, STATIONS
from .embodiment_fixture_wrench import ROOT, frozen, frozen_arms
from .embodiment_fixture_load import MANIFEST_SHA256, load_spec

DIGESTS={
    "shared-controller":"783e93f1232ec18ca894b5adc8d7038940866a939a3f156d5e33f318ea147db2",
    "blend-matrix":MATRIX_SHA,"refit-first":FIRST_SHA,"refit-matrix":SECOND_SHA,"phase-hold":CANDIDATE_HOLD_SHA,
    "slope-load":"dd39e45549e606a0a384bd16943ff75ed35ac3c5beeeac5677360668a202a2a8",
    "stress":"184c3fceab3f9cbe9b0515186e655b3601c3e8af72472d93eb3500d2a4e68491",
    "tool-motion":"e89421354ecd179d90292be1fee88eeae3e470e63e07f7bf51e372abd995f1fd"}


def identity(row,design,task):
    if (row.get("design_sha256"),row.get("task_sha256"))!=(design,task):
        raise ValueError("Design or task digest mismatch")


def actuator(run,names,limits):
    rows=[]
    for name,rating,peak,clips in zip(names,limits,run["peak_requested_nm"],run["clip_counts"],strict=True):
        if not math.isfinite(peak) or peak<0 or type(clips) is not int or clips<0:
            raise ValueError("Invalid simulated output")
        rows.append(dict(joint=name,request_peak_nm=peak,limit_nm=rating,request_margin_nm=rating-peak,clip_updates=clips))
    return dict(joints=rows,limiting=min(rows,key=lambda r:r["request_margin_nm"]),
                simulated_updates=run["updates"],completion=run["status"])


def study():
    archives={key:frozen("embodiment-fixture-"+key+"-v1.json",sha) for key,sha in DIGESTS.items()}
    if any(a["split"]!="development" for a in archives.values()):
        raise ValueError("Unexpected source split")
    manifest=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    tasks={t["task_id"]:t["task_sha256"] for t in manifest["tasks"] if t["split"]=="development"}
    arms={role:(choice,arm) for role,choice,arm in frozen_arms()}
    limits=manifest["qualification"]["output_limits_nm"]
    rows=[]
    for category,choices in archives["shared-controller"]["overall"].items():
        if category not in ("shared","station_specific"):
            continue
        for choice in choices:
            role=choice["role"]
            design,arm=arms[role]
            sha=design["design_sha256"]
            if sha!=manifest["designs"][role] or set(choice["protocol_by_station"])!=set(STATIONS):
                raise ValueError("Unmatched selected design or station roster")
            cells=[]
            for task in STATIONS:
                mode=choice["protocol_by_station"][task]
                def prediction(key,mass):
                    row,=(c for c in archives[key]["cases"] if (c["task_id"],c["role"],c["payload_kg"])==(task,role,mass))
                    identity(row,sha,tasks[task])
                    return row
                inverse=prediction("slope-load",.5)["task_jacobian"]
                stress=prediction("stress",.55)["peaks"]["dynamic_magnitude_pa"]
                motion=prediction("tool-motion",.55)["peaks"]["motion_m"]
                for phase in (0.,.5):
                    def same(c):
                        return c["role"]==role and c["velocity_phase"]==phase
                    blend,=(c for c in archives["blend-matrix"]["cases"] if same(c) and c["task_id"]==task)
                    if mode=="blended":
                        source="blend-matrix"
                        run=blend[mode]
                    elif mode=="late_only":
                        source="refit-first" if task==STATIONS[0] else "refit-matrix"
                        record,=(c for c in archives[source]["cases"] if same(c))
                        run=record["refit"]
                    elif mode=="early_only" and (role,task)==("candidate",STATIONS[0]):
                        source="phase-hold"
                        run,=(c for c in archives[source]["cases"] if c["velocity_phase"]==phase)
                    else:
                        raise ValueError("Selected run has no joined actuator source")
                    identity(run,sha,tasks[task])
                    if run["at_4s"]!=blend[mode]["at_4s"] or run["criterion"]!=blend[mode]["criterion"]:
                        raise ValueError("Selected outcome differs from original controller comparison")
                    cells.append(dict(task_id=task,task_sha256=tasks[task],velocity_phase=phase,protocol=mode,
                                      replay_source=source,dwell_confirmed=run["criterion"]["ever_qualified"],
                                      position_m=run["at_4s"]["position_norm_m"],angle_rad=run["at_4s"]["angle_rad"],
                                      simulated_output=actuator(run,[j.name for j in arm.actuated_joints()],limits),
                                      nominal_command_inverse_dynamics= min(inverse["joint_peaks"],key=lambda j:j["margin_nm"]),
                                      nominal_path_root_stress_witness=stress,
                                      nominal_path_tool_bend=dict(value_m=motion["value"],time_s=motion["time_s"],
                                                                  segment=motion["segment"],subdivision=motion["subdivision"])))
            if (max(c["position_m"] for c in cells)!=choice["max_position_m"]
                    or max(c["angle_rad"] for c in cells)!=choice["max_angle_rad"]
                    or sum(not c["dwell_confirmed"] for c in cells)!=choice["total_dwell_failures"]):
                raise ValueError("Selected objective cannot be reproduced from the phase records")
            rows.append(dict(category=category,choice=choice,design_sha256=sha,forearm_length_m=arm.link("forearm").length_m,
                             forearm_wall_mm=design["wall_mm"],forearm_mass_kg=design["forearm_mass_kg"],cells=cells))
    return dict(schema="daedalus.fixture_selection_audit.v1",split="development",assignments=rows,
                source_sha256=DIGESTS,manifest_sha256=MANIFEST_SHA256,
                evidence_scope=dict(simulated_output="Ideal rigid closed-loop peak joint requests and clipping over "
                                    "transfer plus hold, actual 0.55 kg point payload, sampled at 96 Hz.",
                                    nominal_command_inverse_dynamics="Prescribed nominal compensated Jacobian transfer, "
                                    "0.50 kg commands and modeled load, 108 sampled one-sided sites, transfer only.",
                                    nominal_structure="Original uncompensated finite-difference prescribed transfer, "
                                    "0.55 kg modeled point payload, equivalent static forearm bending. Predictions repeated "
                                    "for station phases; they do not describe the selected closed-loop trajectory.",
                                    missing=["Stress and deflection along actual simulated tracking and hold",
                                             "Measured actuator loads, structural strain and tool deflection",
                                             "Motor/gearbox, thermal and fatigue qualification"]),
                scope="Read-only audit of development archives with regenerated arm identities. No new physical or simulated runs.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
