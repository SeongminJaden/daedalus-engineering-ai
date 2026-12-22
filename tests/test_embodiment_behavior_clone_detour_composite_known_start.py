import json
from pathlib import Path
from projects.manipulator import embodiment_behavior_clone_detour_composite_known_start as model


def test_exact_original_and_no_reset_composite():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-known-start-v1.json"
    d=json.loads(path.read_text())
    motions=d["outbound"]["cases"]
    hold=model.timing.prior
    read=hold.outbound.plant.prior.fb.dynamics.load
    oracle=read(*model.timing.historical.ORACLE)["cases"]["2mm"]["275"]
    assert motions["original"]["motion"]==oracle["motion"]["motion"]
    assert d["comparison"]["original_from_start"]==model.timing.summary(oracle["hold"])
    assert d["comparison"]["original_from_start"]["end_ticks"]["combined"]==62
    baseline=read(*hold.SOURCE)
    assert d["outbound"]["initial_state"]==baseline["initial_state"]
    assert d["outbound"]["controller_sha256"]==baseline["controller_sha256"]
    assert d["outbound"]["command_reference_sha256"]==baseline["command_reference_sha256"]
    assert d["outbound"]["controller_payload_kg"]==d["outbound"]["physical_payload_kg"]==.275
    assert motions["composite"]["applied_commands_nm"][0]==oracle["motion"]["first_motion_applied_nm"]
    assert motions["composite"]["applied_commands_nm"][0]!=baseline["cases"]["composite"]["applied_commands_nm"][0]
    h=d["composite_hold"]
    assert h["initial_state"]=={k:motions["composite"]["actual_final"][k] for k in ("q_rad","v_rad_s")}
    assert h["carried_integral_rad_s2"]==d["outbound"]["frozen_integral_rad_s2"]
    limit=read(*model.timing.SOURCE)["command_residual_limit_nm"]
    assert hold.outbound.leg.hold.combined.windows(h["poses"],h["commands"],limit)==h["first_end_ticks"]
    assert model.timing.summary(h)==d["comparison"]["composite_from_start"]
