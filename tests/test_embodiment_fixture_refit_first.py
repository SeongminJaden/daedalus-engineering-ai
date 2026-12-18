import json
import pytest

from projects.manipulator import embodiment_fixture_refit_first as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_matched_estimator_and_station(monkeypatch):
    monkeypatch.setattr(study,"case",lambda mode,**kw:kw)
    for role,phase in study.CELLS:
        r=study.trial((role,phase))
        assert r["role"]==role and r["task_id"]=="panel_rows-01"
        assert r["early_fit"]==(48,study.fit_shifted if phase else study.estimate_delayed)
        assert r["hold_fit"].keywords["velocity_phase"]==phase
    with pytest.raises(ValueError):
        study.trial(("candidate",1.))


def test_missing_endpoints_are_visible():
    r=dict(role="a",velocity_phase=0.,dwell_change="lost_pass",prior_at_4s=dict(position_norm_m=0.,angle_rad=0.),
           prior_criterion=dict(first_confirmed_s=2.25),refit=dict(at_4s=None,criterion=dict(first_confirmed_s=None)))
    c=study.comparison("t",r)
    assert c["after"] is None and c["change"] is None and c["dwell_change"]=="lost_pass"
    assert study.summarize([c])["position_norm_m"]["max_after"] is None


def test_archive_matrix_and_worst_replay():
    d=json.loads((ROOT/"embodiment-fixture-refit-first-v1.json").read_bytes())
    rows=d["comparisons"]
    assert {(r["task_id"],r["role"],r["velocity_phase"]) for r in rows}=={
        (t,r,p) for t in ("panel_rows-01","panel_rows-02") for r,p in study.CELLS}
    assert d["endpoint_summary"]==study.summarize(rows)
    assert all(r["original_transfer_verified"] for r in d["cases"])
    assert d["included_in_policy_scores"] is False
