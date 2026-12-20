"""Torque-model-only bracket compensation on the same bracket-augmented riser plant."""
import json
from . import embodiment_riser_bracket_structure as structure

PARENT = "embodiment-riser-bracket-structure-v1.json"
PARENT_SHA = "13a7281a81c02adce39473ea9f2e2fa804542072ad4e31ebd428f83d9026b156"


def study(*, early_payload_fit=None):
    adapter = structure.tracking.adapter
    fixture = adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    reference = fixture.load(PARENT,PARENT_SHA)
    control = fixture.load(structure.PARENT,reference["parent_sha256"])
    bracket = fixture.load(adapter.prior.gravity.PARENT,adapter.prior.gravity.PARENT_SHA)["cases"]["nominal"]
    calls = 0
    def compensate(model,predicted_q,predicted_v):
        nonlocal calls
        calls += 1
        return adapter.bracket_terms(model,predicted_q,predicted_v,bracket)
    live, beam = structure.evaluate(torque_addition=compensate, early_payload_fit=early_payload_fit)
    for field in ("condition","raw_spline_sha256","limits","initial_q_rad","initial_velocity_rad_s",
                  "control_hz","plant_hz","bracket_kg","physical_payload_kg"):
        if live[field] != control[field]:
            raise ValueError("Frozen treatment condition differs: "+field)
    if calls != live["augmented"]["updates"] or live["pose_sha256"] != beam["pose_sha256"]:
        raise ValueError("Control update count or tracked structural history differs")
    def case(replay,response):
        failed = list(replay["rigid_failures"])
        for key in ("displacement_pass","support_margin_pass"):
            if not response[key]:
                failed.append(key)
        return dict(rigid=replay["augmented"], rigid_checks=replay["rigid_checks"],
                    pose_sha256=replay["pose_sha256"],failure_reasons=failed,status="fail" if failed else "pass",
                    peak_displacement_m=response["peaks"]["displacement_m"]["displacement_m"],
                    peak_displacement_tick=response["peaks"]["displacement_m"]["tick"],
                    peak_bending_pa=response["peaks"]["bending_pa"]["bending_pa"],
                    minimum_support_nm_rad=response["minimum_support_nm_rad"],
                    support_headroom_nm_rad=response["support_headroom_nm_rad"],
                    max_joint_wrench_residual_nm=response["max_joint_wrench_residual_nm"])
    return dict(schema="daedalus.riser_bracket_compensation.v1",parent_sha256=PARENT_SHA,
                command_sha256=live["raw_spline_sha256"], condition=live["condition"], limits=live["limits"],
                physical_payload_kg=live["physical_payload_kg"], bracket_kg=bracket["mass_kg"],
                torque_model_updates=calls, plant_bracket_calls=live["rk4_bracket_calls"],structural_samples=beam["structural_samples"],
                uncompensated=case(control,reference),compensated=case(live,beam),
                scope="Known nominal rigid bracket enters the command mass matrix and bias at the predicted state. "
                      "Both cases use the same augmented plant, raw reference, gains, predictor, estimator algorithm "
                      "and payload. Fits and observations may change. Exploratory single registered condition. "
                      "Direct bracket wrench included in sampled one-way beam response.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
