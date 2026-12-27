from copy import deepcopy

import numpy as np
import pytest
from projects.manipulator import embodiment_axis_scale_policy_adaptation as study


def test_calibration_transfer_and_untouched_support():
    report = study.report()
    summary = report["results"]["sensor_scale_xyz"]["summary"]
    assert report["training_count"] == 32
    assert all(s["total"]==s["issued"]==18 for s in summary.values())
    assert summary["frozen_regression"]["mean_issued_error_m"] > .003
    assert summary["adapted_regression"]["mean_issued_error_m"] == pytest.approx(
        report["results"]["identity_control"]["summary"]["frozen_regression"]["mean_issued_error_m"])
    assert summary["adapted_radial"]["max_issued_error_m"] < 1e-12
    _,_,radial = study.regression.training(study.fmt.ROOT)
    kernel = study.fmt.read(study.fmt.ROOT,*study.REGRESSION)["model"]
    model = deepcopy(report["models"]["sensor_scale_xyz"])
    assert all(cmd is None for cmd in study.commands(np.ones(3),model,radial,kernel).values())
    model["body"]["coefficients"][0] = 0.
    with pytest.raises(ValueError, match="seal|Changed"):
        study.commands(np.ones(3),model,radial,kernel)


def test_evaluation_labels_cannot_change_fitted_models(monkeypatch):
    initial = study.report()
    original = study.demo.load
    def relabel(root,ref,key):
        rows,teacher = original(root,ref,key)
        if ref==study.demo.TEST:
            rows = [dict(r,label_m=[0.,0.,0.]) for r in rows]
        return rows,teacher
    monkeypatch.setattr(study.demo,"load",relabel)
    varied = study.report()
    assert varied["models"] == initial["models"]
    assert varied["results"] != initial["results"]


def test_unobservable_training_axis():
    with pytest.raises(ValueError,match="Unexcited"):
        study.fit([[0,1,1]],[[0,1,1]],1.)
