import json
import pytest

from projects.manipulator import embodiment_fixture_phase_matrix as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_rank_tradeoff_tie_and_incomplete():
    a=dict(mode="task_jacobian",task_sha256="task",design_sha256="A",status="completed",transfer_samples=97,
           at_2s=dict(position_norm_m=1.,angle_rad=3.),transfer_position_rms_m=2.,transfer_orientation_rms_rad=4.)
    b=dict(a,design_sha256="B",at_2s=dict(position_norm_m=2.,angle_rad=1.))
    assert study.rank(a,b)["lower_error"]==dict(terminal_position_m="baseline",terminal_angle_rad="candidate",
                                                 position_rms_m="tie",orientation_rms_rad="tie")
    assert study.rank(dict(a,status="stopped"),b)["lower_error"] is None
    with pytest.raises(ValueError):
        study.rank(a,dict(b,task_sha256="other"))


def test_baseline_station_routing(monkeypatch):
    monkeypatch.setattr(study,"case",lambda mode,**kw:(mode,kw))
    for phase,estimator in ((0.,study.estimate_delayed),(.5,study.fit_shifted)):
        assert study.baseline(phase)==("task_jacobian",dict(task_id="panel_rows-02",role="baseline",
                                                           early_fit=(48,estimator)))


def test_complete_matrix():
    d=json.loads((ROOT/"embodiment-fixture-phase-matrix-v1.json").read_bytes())
    assert {(r["task_id"],r["velocity_phase"]) for r in d["rankings"]}=={
        (t,p) for t in ("panel_rows-01","panel_rows-02") for p in (0.,.5)}
    assert len({c["matched_raw_history_sha256"] for c in d["checks"]})==4
    for row in d["rankings"]:
        for key,delta in row["baseline_minus_candidate"].items():
            assert row["lower_error"][key]==("baseline" if delta<0 else "candidate" if delta>0 else "tie")
