"""Substitute only the reverse baseline hold mass after an identical delayed transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_mass_swap import equivalent
from .embodiment_reverse_replay import (COM, INTERVALS, REVERSE_SHA256, ROOT, history_digest, predict,
                                        qualified_designs, replay, score)

CONTROL_SHA256 = "99da56b6ad928c6a118ceb0d3e1bf16e506fe98d05d7cb96187a796119037e69"


def frozen(name,digest):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Frozen reverse archive digest mismatch")
    return json.loads(raw)


def half_step_cases():
    control = frozen("embodiment-reverse-replay-v1.json",CONTROL_SHA256)
    return {r["role"]:r for r in control["cases"] if r["velocity_phase"]==.5}


def intervention(label):
    controls = half_step_cases()
    prior = controls["baseline"]
    if label=="known_payload":
        assigned = .55
    elif label=="candidate_fit":
        assigned = controls["candidate"]["fit"]["mass_kg"]
    else:
        raise ValueError("Unknown hold mass intervention")
    if assigned is None:
        raise ValueError("Candidate fit unavailable")
    design = next(r for r in frozen("embodiment-reverse-path-v1.json",REVERSE_SHA256)["cases"] if r["role"]=="baseline")
    _,choice,arm,_ = next(r for r in qualified_designs() if r[0]=="baseline")
    if not design["qualified"] or design["design_sha256"]!=choice["design_sha256"] or prior["design_sha256"]!=choice["design_sha256"]:
        raise ValueError("Unqualified or mismatched baseline")
    checked = {}
    def assign(history):
        digest = history_digest(history[-(INTERVALS+1):])
        if digest!=prior["fit"]["raw_history_sha256"]:
            raise ValueError("Baseline's eligible pre-fit observations and applied torques differ")
        checked["eligible_history_sha256"] = digest
        return assigned
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=192,hold_mass_estimator=assign)
    outcome = score(arm,design,run)
    early = [r for r in run["control_trace"] if r["end_s"]<=2.]
    matches = equivalent(prior["transfer"],outcome["transfer"])
    return dict(intervention=label,assigned_mass_kg=assigned,control_source="replay",design_sha256=choice["design_sha256"],
                full_transfer_history_sha256=history_digest(early),eligible_history_sha256=checked.get("eligible_history_sha256"),
                transfer_matches_baseline=matches,status=run["status"],elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],
                clip_counts=run["clip_steps"],minimum_torque_margin_nm=10.-max(run["peak_requested_nm"]),
                passed_sampled_task=bool(matches and checked and run["status"]=="completed" and outcome["at_4s"]
                                         and outcome["criterion"]["ever_qualified"]),**outcome)


def study():
    original = half_step_cases()["baseline"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(intervention,("known_payload","candidate_fit")))
    if results[0]["full_transfer_history_sha256"]!=results[1]["full_transfer_history_sha256"]:
        raise ValueError("Interventions differ before hold onset")
    baseline = dict(intervention="baseline_fit",control_source="archived",assigned_mass_kg=original["fit"]["mass_kg"],
                    **{k:original[k] for k in ("design_sha256","status","elapsed_s","stop_joints","clip_counts",
                       "minimum_torque_margin_nm","passed_sampled_task","transfer","criterion","at_4s")})
    return dict(schema="daedalus.reverse_hold_mass_intervention.v1",source_sha256=CONTROL_SHA256,
                qualified_path_sha256=REVERSE_SHA256,arm="baseline",velocity_phase=.5,position_phase=0.,transfer_s=2.,
                hold_s=2.,physical_payload_kg=.55,transfer_model_kg=.5,payload_center_tool_m=COM,
                controller_hz=96,plant_hz=192,score_hz=48,limits_nm=[10.]*6,position_limit_m=.0005,
                speed_limit_m_s=.001,dwell_s=.25,cases=[baseline,*results],
                scope="Hold-onset substitutions in one synthetic reverse transfer. Known payload is an oracle control. "
                      "The other substitution uses the candidate's archived fitted mass with baseline mechanics.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
