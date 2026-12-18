from copy import deepcopy
import numpy as np
import pytest
from projects.manipulator import embodiment_payload_estimate as model
from projects.manipulator import embodiment_fixture_integral as panel


def test_time_weighted_equations_are_summed_before_regression(monkeypatch):
    monkeypatch.setattr(model,"inverse_dynamics",lambda *args:np.zeros(6))
    monkeypatch.setattr(model,"point_terms",lambda arm,q,*args:(np.zeros((6,6)),np.full(6,q[0]),np.zeros(6)))
    # Slopes 1 and 3 over durations 1 and 2. Both observations are unit torque.
    rows=[dict(start_s=l,end_s=r,q_rad=[pos]*6,qd_rad_s=[0.]*6,applied_nm=[1.]*6)
          for l,r,pos in [(0.,0.,0.),(0.,1.,2.),(1.,3.,4.)]]
    assert model.estimate(None,rows,intervals=2)["mass_kg"]==pytest.approx(4/10)
    assert model.estimate(None,rows,intervals=2,sum_over_time=True)["mass_kg"]==pytest.approx(3/7)
    rows[2]["q_rad"]=[-3.]*6  # slopes 1 and -.5 cancel after time weighting
    assert model.estimate(None,rows,intervals=2,sum_over_time=True)["mass_kg"] is None


def test_controls_cover_only_first_station_and_require_matching_evidence():
    controls=panel.controls()
    assert len(controls)==4 and {r["task_id"] for r in controls.values()}=={panel.FIRST}
    prior=controls["candidate",.5]
    row=deepcopy(prior)
    row["passed_sampled_task"]=False
    assert not panel.compare(prior,row)["integrated"]["passed_sampled_task"]
    row["hold_fit"]["raw_history_sha256"]="wrong"
    with pytest.raises(ValueError,match="evidence"):
        panel.compare(prior,row)
