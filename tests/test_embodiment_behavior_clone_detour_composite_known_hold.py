import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_composite_known_hold as model


def test_mass_only_handoff_historical_oracle_and_gate():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-known-hold-v1.json"
    doc=json.loads(p.read_text())
    read=model.prior.outbound.plant.prior.fb.dynamics.load
    baseline=read(*model.SOURCE)
    oracle=read(*model.historical.ORACLE)["cases"]["2mm"]["275"]["hold"]
    assert doc["original_known_at_start"]==model.summary(oracle)
    assert not doc["known_at_start_same_hold_arrival"]
    for name,r in doc["cases"].items():
        hold=r["hold"]
        old=baseline["cases"][name]
        assert hold["initial_state"]==old["initial_state"] and hold["poses"][0]==old["poses"][0]
        assert hold["carried_integral_rad_s2"]==old["carried_integral_rad_s2"]
        assert hold["commands"][0]["integral_rad_s2"]==old["commands"][0]["integral_rad_s2"]
        diff=np.subtract(hold["commands"][0]["requested_nm"],old["commands"][0]["requested_nm"])
        assert np.max(abs(diff))>0
        np.testing.assert_allclose(diff,r["first_command_change_nm"])
        windows=model.prior.outbound.leg.hold.combined.windows(hold["poses"],hold["commands"],baseline["command_residual_limit_nm"])
        assert windows==hold["first_end_ticks"] and model.summary(hold)==r["corrected"]
        assert len(hold["commands"])<=72
