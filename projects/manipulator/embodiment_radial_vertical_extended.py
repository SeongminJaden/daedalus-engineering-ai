"""Two final timing trials for the frozen first vertical connection."""
import json
from . import embodiment_radial_vertical_retiming as prior

PARENT = "eeb6c2f8532a1640ec5bf25bb96d2ac4b81284314698a47ec910cdc421c29b8e"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-radial-vertical-extended-v1.json")


def audit():
    paths=prior.baseline.paths
    src=paths.radial.previous.pinned(prior.ARCHIVE,PARENT)
    controls=src["cases"]
    arm=paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    if (paths.transfer.wall.properties(arm)["design_sha256"]!=src["design_sha256"]
            or [r["ticks"] for r in controls]!=[8,16,24] or prior.shortest(controls)!=src["selected_ticks"]
            or (src["control_hz"],src["plant_hz"],src["payload_kg"],src["kp"],src["kd"])!=(32,256,.125,36,12)):
        raise ValueError("Control protocol mismatch")
    measure=prior.physics.schedule.stock_evaluator(arm)
    cases=[]
    for ticks in (32,40):
        run=prior.replay(arm,src["prescribed_reset"],src["end_q_rad"],ticks,src["goal_m"],src["limits"],measure)
        original=next((s["task_error_m"] for s in run["trace"] if s["tick"]==8),None)
        cases.append(dict(ticks=ticks,deadline_s=ticks/32,extra_time_s=(ticks-8)/32,error_at_original_deadline_m=original,run=run))
    selected=prior.shortest(controls+cases)
    return dict(schema="daedalus.radial_vertical_extended.v1",sources={prior.ARCHIVE.name:PARENT},
                **{k:src[k] for k in ("task","design_sha256","model_sha256","command_sha256","prescribed_reset","end_q_rad",
                                     "source_subgoal_time_s","limits","kp","kd","payload_kg","achieved_handoff","goal_m","control_hz","plant_hz","seed")},
                controls=[dict(ticks=c["ticks"],case_sha256=prior.digest(c),metrics=c["run"]["metrics"],checks=c["run"]["checks"],
                               min_gap_mm=c["run"]["min_gap_mm"],error_at_original_deadline_m=c["error_at_original_deadline_m"]) for c in controls],
                new_cases=cases,selected_ticks=selected,successors="unassessed_beyond_first_leg" if selected else "blocked_no_passing_schedule",
                scope="Minimum among five tested durations for one prescribed-rest leg; schedule exploration complete")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
