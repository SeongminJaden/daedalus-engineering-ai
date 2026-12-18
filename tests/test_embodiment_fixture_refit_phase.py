from copy import deepcopy
import pytest
from projects.manipulator import embodiment_fixture_early as early
from projects.manipulator import embodiment_fixture_refit as refit
from projects.manipulator import embodiment_fixture_refit_phase as phase


def test_both_callbacks_shift_estimator_velocity_only(monkeypatch):
    observed=[]
    def capture(arm,rows,intervals):
        observed.append((intervals,rows[-1]["q_rad"][0],rows[-1]["qd_rad_s"][0]))
        return dict(status="insufficient_torque_sensitivity",mass_kg=None)
    monkeypatch.setattr(early,"estimate",capture)
    monkeypatch.setattr(refit,"estimate",capture)
    rows=[dict(start_s=i/96,end_s=(i+1)/96,q_rad=[0.]*6,qd_rad_s=[.001]*6,applied_nm=[1.]*6)
          for i in range(191)]
    initial=dict(rows[0],start_s=0.,end_s=0.,applied_nm=None)
    early.fit_first(None,[initial]+rows[:12],intervals=12,velocity_phase=phase.PHASE)
    refit.refit(None,rows,dict(raw_history_sha256=phase.history_digest(rows[-49:])),velocity_phase=phase.PHASE)
    assert observed == [(12,0.,.005),(48,0.,.005)]


def test_pair_rejects_different_shifted_prehold_evidence_and_retains_failure():
    zero=phase.source()["cases"][0]
    row=dict(zero,prehold_evidence=dict(raw_history_sha256="shifted"),passed_sampled_task=False)
    repeat=deepcopy(row)
    repeat["hold_fit"]["raw_history_sha256"]="shifted"
    assert not phase.pair(zero,row,repeat)["single"]["passed_sampled_task"]
    repeat["prehold_evidence"]["raw_history_sha256"]="wrong"
    with pytest.raises(ValueError,match="differ"):
        phase.pair(zero,row,repeat)
