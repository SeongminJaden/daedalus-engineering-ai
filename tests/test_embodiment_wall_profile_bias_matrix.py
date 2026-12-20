from copy import deepcopy
import json

from projects.manipulator import embodiment_wall_profile_bias_matrix as s


def test_failed_and_incomplete_attribution():
    control = s.bias.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA)
    old = s.bias.prior.ref.frozen("embodiment-wall-profile-bias-negative-v1.json",s.NEGATIVE_SHA)
    trial = deepcopy(old["cases"][0]["trial"])
    assert s.cell(-20,trial,control)["failure_reasons"] == ["insufficient_lower_margin"]
    trial.update(sample_count=9,joint_pass=False)
    trial["rigid"]["completed"] = False
    assert s.cell(-20,trial,control)["failure_reasons"] == ["incomplete_replay"]


def test_archive_retains_all_six_outcomes():
    archive = json.loads((s.bias.prior.ref.ROOT/"embodiment-wall-profile-bias-matrix-v1.json").read_bytes())
    assert archive == s.study()
    for p in archive["profiles"]:
        neg, center, pos = p["cells"]
        assert [r["reading_error_um"] for r in p["cells"]] == [-20,0,20]
        assert not neg["passed"] and center["passed"] and not p["all_three_pass"]
        assert ("transfer_tracking" in pos["failure_reasons"]) == (pos["tracking_margin_m"] < 0)
