from copy import deepcopy
import json

from projects.manipulator import embodiment_wall_profile_torque as s


def inputs():
    ref=s.bias.prior.ref
    return (ref.frozen("embodiment-wall-profile-bias-negative-v1.json",s.matrix.NEGATIVE_SHA),
            ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA))


def test_prefix_comparison_reports_changed_and_incomplete_histories():
    archive,control=inputs()
    old=archive["cases"][0]
    trial=deepcopy(old["trial"])
    assert s.compare(old,trial,control)["prefix_matches_fully_biased"] is True
    trial["prefix_sha256"]="different"
    assert s.compare(old,trial,control)["prefix_matches_fully_biased"] is False
    trial.update(prefix_count=10,sample_count=10,joint_pass=False)
    trial["rigid"]["completed"]=False
    result=s.compare(old,trial,control)
    assert result["prefix_matches_fully_biased"] is None
    assert result["torque_calibrated"]["failure_reasons"]==["incomplete_replay"]


def test_torque_only_geometry_wiring(monkeypatch):
    seen={}
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",lambda n,**kwargs:seen.update(kwargs))
    s.replay([.4,.6,.9,1.])
    assert seen == dict(wall_mm=5.94,indicated_mm=5.92,torque_matches_physical=True,adoption_fractions=[.4,.6,.9,1.])


def test_frozen_comparisons_replay_each_verdict():
    archive,control=inputs()
    result=json.loads((s.bias.prior.ref.ROOT/"embodiment-wall-profile-torque-v1.json").read_bytes())
    assert result["torque_wall_mm"]==result["actual_wall_mm"]==5.94
    assert result["estimator_wall_mm"]==result["predictor_wall_mm"]==5.92
    assert result["common_calibrated_prefix_and_fit_verified"]
    for old,case in zip(archive["cases"],result["cases"],strict=True):
        assert case == s.compare(old,case["trial"],control)
        assert case["prefix_matches_fully_biased"] is False
