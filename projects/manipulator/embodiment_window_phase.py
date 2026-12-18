"""Replay the fixed 48-interval adaptation at the second velocity phase and compare four cells."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_encoder_origin import quantized_history
from .embodiment_history_window import INTERVALS, PHASE_SHA256, ROOT, evaluate_window
from .embodiment_hold_dwell import CONTROL_SHA256, source as shifted_source

ZERO_LONG_SHA256 = "4d1ba133ebf74dd1a155f9b9087cc49329ba29bd2696595a161baf6f38b282cf"


def archive(name,digest):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Frozen control digest mismatch")
    return json.loads(raw)


def shifted(role):
    case = shifted_source()[role]
    return evaluate_window(role,case,case["fit"],lambda rows:quantized_history(rows,0.,.5))


def compare_cell(phase,baseline,longer):
    if baseline["role"]!=longer["role"] or phase!=baseline["velocity_phase"]:
        raise ValueError("Pair windows within each frozen arm and encoder phase")
    end = next((r for r in longer["samples"] if r["tick"]==192),None)
    valid = (baseline["verified_against_prior"] and longer["transfer_matches_archive"]
             and longer["control_fit"] is not None and longer["longer_fit"]["mass_kg"] is not None)
    delta = None
    if valid and end and baseline["at_4s"]:
        delta = end["position_norm_m"]-baseline["at_4s"]["position_norm_m"]
    return dict(role=longer["role"],velocity_phase=phase,control=baseline,verified_pair=valid,
                mass_48_kg=longer["mass_kg"],fit_48_status=longer["longer_fit"]["status"],
                criterion_48=longer["criterion"],at_4s_48=end,terminal_position_change_m=delta,
                passed_48=bool(valid and end and longer["status"]=="completed" and longer["criterion"]["ever_qualified"]),
                status_48=longer["status"],stop_joints_48=longer["stop_joints"],clip_counts_48=longer["clip_counts"],
                minimum_torque_margin_48_nm=longer["minimum_torque_margin_nm"])


def study():
    zero = archive("embodiment-history-window-v1.json",ZERO_LONG_SHA256)
    short = archive("embodiment-phase-dwell-v1.json",PHASE_SHA256)
    indexed = {(r["role"],r["velocity_phase"]):r for r in short["comparison"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        new = list(pool.map(shifted,("candidate","baseline")))
    cells = [compare_cell(phase,indexed[row["role"],phase],row)
             for phase,rows in ((0.,zero["cases"]),(.5,new)) for row in rows]
    return dict(schema="daedalus.window_phase.v1",short_phase_sha256=PHASE_SHA256,
                long_zero_sha256=ZERO_LONG_SHA256,shifted_early_sha256=CONTROL_SHA256,control_intervals=24,
                evaluated_intervals=INTERVALS,physical_payload_kg=.55,nominal_payload_kg=.5,controller_hz=96,
                plant_hz=192,score_hz=48,position_phase=0.,velocity_phases=[0.,.5],position_step_rad=zero["position_step_rad"],
                velocity_step_rad_s=.01,transfer_s=2.,hold_s=2.,position_limit_m=.0005,speed_limit_m_s=.001,
                dwell_s=.25,limits_nm=[10.]*6,shifted_cases=new,cells=cells,
                scope="Single synthetic transfer. Same two windows ending at the last delivered observation, frozen designs, "
                      "controller and sampled dwell rule in all four cells. Zero-phase outcomes are archived controls.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
