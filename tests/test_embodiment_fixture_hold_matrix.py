import json
import pytest

from projects.manipulator import embodiment_fixture_hold_matrix as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_short_hold_failure_and_threshold_exit_retained():
    samples=[dict(tick=96+i,time_s=(96+i)/48,position_norm_m=x,speed_m_s=0.) for i,x in enumerate((0.,.002))]
    row=dict(hold_samples=samples,velocity_phase=0.,status="stopped",criterion=study.dwell(samples),at_4s=None)
    summary=study.summarize("panel_rows-02","baseline",row)
    assert not summary["criterion"]["ever_qualified"] and summary["at_4s"] is None
    assert summary["observed_exits_s"]==[97/48]
    with pytest.raises(ValueError):
        study.summarize("panel_rows-02","baseline",dict(row,criterion={}))


def test_complete_matrix_and_new_transfer_parity():
    d=json.loads((ROOT/"embodiment-fixture-hold-matrix-v1.json").read_bytes())
    assert {(r["task_id"],r["role"],r["velocity_phase"]) for r in d["rows"]}=={
        (t,r,p) for t in ("panel_rows-01","panel_rows-02") for r in ("baseline","candidate") for p in (0.,.5)}
    assert d["assigned"]==8 and d["confirmed"]==sum(r["criterion"]["ever_qualified"] for r in d["rows"])
    assert d["observed_exits"]==sum(len(r["observed_exits_s"]) for r in d["rows"])
    old=study.frozen("embodiment-fixture-phase-matrix-v1.json",study.TRANSFER_MATRIX)
    for key,row in zip(("zero","half"),d["second_baseline"],strict=True):
        study.verify_transfer(old["second_baseline"][key],row)
