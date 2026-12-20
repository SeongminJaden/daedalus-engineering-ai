"""Complete the heavy-arm replay using heavy controller dynamics and the reference payload estimator."""
import json
from .embodiment_fixture_section_models import SECTIONS, trial, ref
from .embodiment_fixture_tracked_load import CELL

PREFIX_SHA="bc0aaaa92a40f9abb8bf7130ab56357ea9b51238f9daf1e90c98ad3fbc5ef4c7"


def assess(run,actual):
    first,second=run["fit"],run["hold_fit"]
    late=second["late_fit"] if second else None
    def error(fit):
        return None if not fit or fit["mass_kg"] is None else fit["mass_kg"]-actual
    return dict(early_mass_error_kg=error(first),late_fit_error_kg=error(late),hold_model_mass_error_kg=error(second),
                completed=run["status"]=="completed" and run["at_4s"] is not None,
                dwell_achieved=run["criterion"]["ever_qualified"],any_clipping=any(run["clip_counts"]))


def study():
    prefix=ref.frozen("embodiment-fixture-section-models-v1.json",PREFIX_SHA)
    heavy=SECTIONS[-1]
    prior,=(r["result"] for r in prefix["cases"] if r["predictor_section_mm"]==r["torque_section_mm"]==list(heavy))
    run=trial(heavy,predictor_uses_plant=True,torque_uses_plant=True)
    actual=prefix["plant_payload_kg"]
    return dict(schema="daedalus.fixture_section_hold.v1",prefix_source_sha256=PREFIX_SHA,task_sha256=prefix["task_sha256"],
                task_id=CELL[0],plant_predictor_and_torque_section_mm=heavy,estimator_section_mm=SECTIONS[0],
                physical_payload_kg=actual,archived_prefix_position_rms_m=prior["transfer_position_rms_m"],
                run=run,assessment=assess(run,actual),scope="Complete 2 s transfer and 2 s terminal hold unless stopped by "
                "joint travel. Delayed adaptive payload estimates use the reference forearm geometry. Physical mass "
                "enters only the plant and post-run error calculation. Rigid simulation with synthetic output limits.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
