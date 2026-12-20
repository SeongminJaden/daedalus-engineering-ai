"""Isolate the geometry used to infer payload from two delayed observation windows."""
import json
from .embodiment_fixture_section_hold import SECTIONS, trial, ref, assess

HOLD_SHA="92db6366c1d8ee0ea9039e1ec0504068b980bf0f4a53c22e21edfaea4f018005"


def compare(previous,current):
    if previous["fit"]["raw_history_sha256"]!=current["fit"]["raw_history_sha256"]:
        raise ValueError("Different observations before the first estimate")
    for key in ("update_index","update_s","intervals"):
        if previous["fit"][key]!=current["fit"][key]:
            raise ValueError("First estimate schedule differs")
    def delta(site,key):
        if current[site] is None or previous[site] is None:
            return None
        return current[site][key]-previous[site][key]
    return dict(first_fit_input_sha256=current["fit"]["raw_history_sha256"],
                transfer_position_rms_change_m=current["transfer_position_rms_m"]-previous["transfer_position_rms_m"],
                terminal_position_change_m=delta("at_4s","position_norm_m"),terminal_angle_change_rad=delta("at_4s","angle_rad"))


def study():
    prior=ref.frozen("embodiment-fixture-section-hold-v1.json",HOLD_SHA)
    heavy=SECTIONS[-1]
    run=trial(heavy,predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=True)
    mass=prior["physical_payload_kg"]
    return dict(schema="daedalus.fixture_section_estimator.v1",source_sha256=HOLD_SHA,task_id=prior["task_id"],
                task_sha256=prior["task_sha256"],physical_payload_kg=mass,estimator_section_mm=heavy,
                previous_estimator_section_mm=prior["estimator_section_mm"],run=run,assessment=assess(run,mass),
                previous_assessment=prior["assessment"],paired=compare(prior["run"],run),
                scope="Only the estimator geometry changes, in both delayed fits. Subsequent observations may change "
                      "after the first update. Physical payload is used for simulation and post-run error calculation.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
