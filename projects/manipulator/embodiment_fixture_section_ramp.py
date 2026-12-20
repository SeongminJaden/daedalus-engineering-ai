"""Four-update causal adoption of the station 01 half-bin early mass estimate."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_early_structure import ref, trial, SECTIONS, assess, record, HALF_SHA, BEAM_SHA

STRUCTURE_SHA = "8f6856eea8cf01cd218e1f9851d43caf4acc6cb69d0f4af7672d1ad845a74e83"
TASK = "panel_rows-01"


def run_case(updates, *, phases=(), task_id=TASK, velocity_phase=.5, observe=None, dims=SECTIONS[-1], controller_dims=None, adoption_fractions=None, estimator_matches_physical=False, torque_matches_physical=False, predictor_matches_physical=False, command_input=None):
    control = ref.frozen("embodiment-fixture-section-early-structure-v1.json", STRUCTURE_SHA)
    spec = ref.load_spec((ref.ROOT / "embodiment-task-family-v1.json").read_bytes())
    states = []
    prefix = hashlib.sha256()

    def capture(i, sub, q, v, a, tau):
        tick = i*2+sub
        if tick != len(states):
            raise ValueError("Noncontiguous plant samples")
        if i < 49:
            record(prefix, [i, sub, q.tolist(), v.tolist(), a.tolist(), tau.tolist()])
        states.append(dict(tick=tick, time_s=tick/192, q_rad=q.tolist(), velocity_rad_s=v.tolist(),
                           acceleration_rad_s2=a.tolist(), applied_nm=tau.tolist()))

    run = trial(dims, **({"command_input":command_input} if command_input is not None else {}), task_id=task_id, velocity_phase=velocity_phase, retain_early_mass=True,
                predictor_uses_plant=True, torque_uses_plant=True, estimator_uses_plant=True,
                **({"predictor_matches_physical":True} if predictor_matches_physical else {}),
                **({"torque_matches_physical":True} if torque_matches_physical else {}),
                **({"estimator_matches_physical":True} if estimator_matches_physical else {}),
                early_ramp_updates=updates, plant_sample=capture, controller_dims=controller_dims,
                **({"adoption_fractions":adoption_fractions} if adoption_fractions is not None else {}))
    mesh = ref.frozen("embodiment-fixture-beam-convergence-v1.json", BEAM_SHA)
    if command_input is None:
        arm, task, _ = ref.inputs("candidate", task_id)
    else:
        arm,task=command_input["model"],command_input["task"]
    def screen(samples):
        return assess(arm,list(dims),dict(states=samples, physical_payload_kg=spec["evaluator_only"]["physical_payload_kg"]),
                      spec["controller"]["known_payload_center_tool_m"],
                      mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"],
                      control["specified_support_nm_rad"], control["budget_m"], observe=observe) if samples else None

    result = dict(updates_to_adopt=updates, prefix_sha256=prefix.hexdigest(), prefix_count=min(len(states),98),
                  task_sha256=task["task_sha256"], run=run, structure=screen(states), sample_count=len(states))
    if phases:
        result["phases"] = {name: screen(states[start:stop]) for name,start,stop in phases}
    return result


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        immediate, ramp = pool.map(run_case, (1,4))
    rigid = ref.frozen("embodiment-fixture-section-early-phase-v1.json", HALF_SHA)
    structural = ref.frozen("embodiment-fixture-section-early-structure-v1.json", STRUCTURE_SHA)
    control, = (r for r in rigid["cases"] if r["task_id"]==TASK)
    prior, = (r for r in structural["cases"] if r["task_id"]==TASK and r["velocity_phase"]==.5)
    if immediate["run"]!=control["early_only"] or immediate["structure"]!=prior["structure"]:
        raise ValueError("Immediate control differs from frozen replay")
    if (immediate["prefix_sha256"]!=ramp["prefix_sha256"] or immediate["prefix_count"]!=ramp["prefix_count"]
            or ramp["prefix_count"]!=98 or immediate["run"]["fit"]!=ramp["run"]["fit"]):
        raise ValueError("Pre-update comparison failed")
    return dict(schema="daedalus.fixture_section_ramp.v1",task_id=TASK,velocity_phase=.5,
                rigid_control_sha256=HALF_SHA,structural_control_sha256=STRUCTURE_SHA,
                first_update=49, weights=[.25,.5,.75,1.], immediate=immediate,ramp=ramp,
                budget_m=structural["budget_m"],specified_support_nm_rad=structural["specified_support_nm_rad"],
                scope="Both estimates use the same completed delayed observations. Structural loads are "
                      "one-way sampled equivalent-static estimates. One synthetic development condition.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
