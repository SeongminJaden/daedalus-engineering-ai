import json
import pytest

from projects.manipulator import embodiment_fixture_hold_oracle as study
from projects.manipulator.embodiment_fixture_wrench import ROOT
from projects.manipulator.embodiment_hold_dwell import dwell


def test_preserve_observed_estimate_and_reject_other_history(monkeypatch):
    measured=dict(update_index=49,last_sample_s=.5,raw_history_sha256="a",mass_kg=.5486)
    evidence=object()
    def observe(arm,history):
        assert history is evidence
        return measured
    monkeypatch.setattr(study,"estimate_delayed",observe)
    result=study.override(None,evidence,dict(measured),.55)
    assert result["observed_fit"]==measured and result["observed_fit"]["mass_kg"]==.5486
    assert result["mass_kg"]==.55
    with pytest.raises(ValueError):
        study.override(None,evidence,dict(measured,raw_history_sha256="b"),.55)


def test_oracle_excluded_and_frozen_control_retained():
    d=json.loads((ROOT/"embodiment-fixture-hold-oracle-v1.json").read_bytes())
    assert d["included_in_policy_scores"] is False
    assert d["intervention"]["observed_fit"]==d["fitted_control"]["fit"]
    assert d["fitted_control"]["criterion"]["ever_qualified"] is False
    assert d["oracle"]["updates"]==384 and len(d["oracle"]["hold_samples"])==97
    assert d["oracle"]["criterion"]==dwell(d["oracle"]["hold_samples"])
