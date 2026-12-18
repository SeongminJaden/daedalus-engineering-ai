import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_early as early
from projects.manipulator import embodiment_path_replay as engine


def history():
    return [dict(start_s=max(i-1,0)/96,end_s=i/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                 applied_nm=[0.]*6 if i else None) for i in range(49)]


@pytest.mark.parametrize("change",["future","actual","requested","extra"])
def test_fit_rejects_invalid_or_privileged_evidence(change):
    rows=history()
    if change=="future":
        rows[-1]["end_s"]+=1/96
    elif change=="actual":
        rows[0]["actual_mass"]=.55
    elif change=="requested":
        rows[1]["applied_nm"][0]=12.
    else:
        rows.append(rows[-1])
    with pytest.raises(ValueError):
        early.fit_first(None,rows)


def test_hook_supplies_initial_measurement_and_prior_clipped_controls_once(monkeypatch):
    class Arm:
        dof=6
        def within_limits(self,*args,**kwargs):
            return True
    monkeypatch.setattr(engine,"point_terms",lambda *args:(np.zeros((6,6)),np.zeros(6),np.zeros(6)))
    monkeypatch.setattr(engine,"mass_matrix",lambda *args:np.eye(6))
    monkeypatch.setattr(engine,"inverse_dynamics",lambda *args:np.full(6,30.))
    monkeypatch.setattr(engine,"errors",lambda *args:{"total":[0.,0.]})
    records=[]
    def fit(samples):
        records.append(samples)
        return .51
    run=engine.replay(Arm(),{"waypoints":[{"q_rad":[0.]*6}]*2},6,10.,plant_substeps=1,
                      observation_delay_updates=1,early_payload_update=(2,fit))
    assert len(records)==1
    initial,*completed=records[0]
    assert initial["end_s"]==0. and initial["applied_nm"] is None
    assert completed==[{k:row[k] for k in initial} for row in run["control_trace"][:2]]
    assert completed[0]["applied_nm"]==[10.]*6
    assert completed[-1]["end_s"]==pytest.approx(run["control_trace"][3]["observation_timestamp_s"])
    assert completed[-1]["end_s"]<run["control_trace"][3]["start_s"]
