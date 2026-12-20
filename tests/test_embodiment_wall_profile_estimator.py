from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_wall_profile_estimator as s


def inputs():
    ref=s.bias.prior.ref
    return (ref.frozen("embodiment-wall-profile-bias-negative-v1.json",s.matrix.NEGATIVE_SHA),
            ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA))


def test_changed_prefix_rejected_and_missing_samples_preserved():
    archive,control=inputs()
    old=archive["cases"][0]
    trial=deepcopy(old["trial"])
    trial["prefix_sha256"]="different"
    with pytest.raises(ValueError,match="before the estimator"):
        s.compare(old,trial,control)
    trial.update(prefix_count=5,sample_count=5,joint_pass=False)
    trial["rigid"]["completed"]=False
    result=s.compare(old,trial,control)
    assert not result["common_pre_adoption_verified"]
    assert result["estimator_calibrated"]["failure_reasons"]==["incomplete_replay"]


def test_isolated_geometry_wiring(monkeypatch):
    seen={}
    def capture(n,**kwargs):
        seen.update(kwargs)
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",capture)
    s.replay([.4,.6,.9,1.])
    assert (seen["wall_mm"],seen["indicated_mm"],seen["estimator_matches_physical"])==(5.94,5.92,True)


def test_archive_matches_frozen_inputs():
    archive, control=inputs()
    result=json.loads((s.bias.prior.ref.ROOT/"embodiment-wall-profile-estimator-v1.json").read_bytes())
    assert len(result["cases"])==2
    assert result["estimator_wall_mm"]==result["actual_wall_mm"]==5.94
    assert result["predictor_wall_mm"]==result["torque_wall_mm"]==5.92
    for old, case in zip(archive["cases"],result["cases"],strict=True):
        assert case == s.compare(old,case["trial"],control)
        assert case["common_pre_adoption_verified"]
        assert case["trial"]["run"]["fit"]["mass_kg"] != case["fully_biased_fit_kg"]
