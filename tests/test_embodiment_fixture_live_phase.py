from copy import deepcopy
import json

import pytest

from projects.manipulator.embodiment_fixture_live_phase import ZERO_SHA, assess, fit_shifted
from projects.manipulator.embodiment_fixture_wrench import ROOT, frozen


def test_history_timing_and_failed_pair_controls():
    zero=frozen("embodiment-fixture-live-mass-v1.json",ZERO_SHA)["with_update"]
    for key in ("raw_history_sha256","update_index","last_sample_s"):
        changed=deepcopy(zero)
        changed["fit"][key]=None
        with pytest.raises(ValueError):
            assess(zero,changed)
    stopped=dict(zero,status="sampled_joint_travel_violation",at_2s=None)
    assert assess(zero,stopped)["phase_minus_zero"] is None


def test_only_velocity_grid_phase_changes(monkeypatch):
    def capture(arm,history,**kw):
        assert kw==dict(intervals=48,velocity_phase=.5)
        assert history is data
        return 1
    data=[]
    monkeypatch.setattr("projects.manipulator.embodiment_fixture_live_phase.fit_first",capture)
    assert fit_shifted(None,data)==1


def test_archived_terminal_change_replays():
    result=json.loads((ROOT/"embodiment-fixture-live-phase-v1.json").read_bytes())
    zero,half=result["zero"],result["half"]
    assert half["fit"]["raw_history_sha256"]==zero["fit"]["raw_history_sha256"]==result["matched_raw_history_sha256"]
    assert half["fit"]["mass_kg"]!=zero["fit"]["mass_kg"]
    assert half["transfer_samples"]==zero["transfer_samples"]==97
    assert result["phase_minus_zero"]["terminal_position_norm_m"]==half["at_2s"]["position_norm_m"]-zero["at_2s"]["position_norm_m"]
