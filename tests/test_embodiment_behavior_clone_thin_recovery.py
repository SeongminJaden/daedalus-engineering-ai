import json
import pytest
from projects.manipulator import embodiment_behavior_clone_thin_recovery as m


@pytest.mark.parametrize("mode",["stale","corrected"])
def test_recovery_state_and_independent_dwell(mode):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-thin-recovery-v1.json").read_text())
    m.fb.bc.verify(d)
    parent=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    src=m.fb.dynamics.load(m.prior.previous.SOURCE,parent["source_sha256"])
    row=d["cases"][mode]
    assert row["controller_sha256"]==src["sections"]["3" if mode=="stale" else "2"]["arm_sha256"]
    assert d["initial_state"]==parent["stale"]["last_state"] and any(d["initial_state"]["v_rad_s"])
    assert d["original_termination"]=="budget_exhausted" and not d["original_verification"]["eligible"]
    hold=row["loaded"]["hold"]
    for field in ("speed_m_s","position_error_base_m"):
        assert hold["trace"][0][field]==parent["stale"]["loaded"]["hold"]["trace"][-1][field]
    assert len(hold["trace"])<=d["recovery_budget_ticks"]+1
    assert hold["clipped_updates"]==0 and hold["clearance"]["observed_sampled_pass"]
    plant=m.access.geometry(m.access.loaded.model.source.matched.inputs()[-2],src["sections"])
    assert row["verification"]==m.access.tare.access.check_hold(plant,src["goal_q_rad"],row)
    if mode=="corrected":
        assert hold["termination"]=="confirmed" and row["verification"]["first_confirmed_tick"]==66
        assert row["loaded"]["release_state"]==row["last_state"]
    else:
        assert hold["termination"]=="budget_exhausted" and len(hold["trace"])==73
        assert "release_state" not in row["loaded"]
