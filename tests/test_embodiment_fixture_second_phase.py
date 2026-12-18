import json
import pytest

from projects.manipulator import embodiment_fixture_second_phase as study
from projects.manipulator.embodiment_fixture_slope_tracking import ROOT, nominal_cell


def test_row_specific_command_and_estimator(monkeypatch):
    rows=[dict(task_id=t,role="candidate",payload_kg=.5,status="evaluated") for t in ("panel_rows-01",study.TASK)]
    assert nominal_cell(rows,.5,task_id=study.TASK) is rows[1]
    with pytest.raises(ValueError):
        nominal_cell(rows[:1],.5,task_id=study.TASK)
    monkeypatch.setattr(study,"case",lambda mode,**kwargs: kwargs)
    for phase,fn in ((0.,study.estimate_delayed),(.5,study.fit_shifted)):
        assert study.trial(phase)==dict(task_id="panel_rows-02",role="candidate",early_fit=(48,fn))
    with pytest.raises(ValueError):
        study.trial(.25)


def test_paired_evidence_and_endpoint_deltas():
    report=json.loads((ROOT/"embodiment-fixture-second-phase-v1.json").read_bytes())
    z,h=report["zero"],report["half"]
    assert z["task_sha256"]==h["task_sha256"] and z["design_sha256"]==h["design_sha256"]
    assert z["fit"]["raw_history_sha256"]==h["fit"]["raw_history_sha256"]==report["matched_raw_history_sha256"]
    for row in (z,h):
        assert row["fit"]["last_sample_s"]==.5 and row["fit"]["update_s"]==49/96
        assert row["transfer_samples"]==97
    for key in ("position_norm_m","angle_rad"):
        assert report["phase_minus_zero"]["terminal_"+key]==h["at_2s"][key]-z["at_2s"][key]
