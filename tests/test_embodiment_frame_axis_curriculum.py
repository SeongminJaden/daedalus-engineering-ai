import pytest
from projects.manipulator import embodiment_frame_axis_curriculum as study


def test_sealed_training_before_evaluation(monkeypatch):
    real = study.fmt.read
    def only_training(root,name,sha):
        assert name != study.audit.CARTON[0]
        return real(root,name,sha)
    monkeypatch.setattr(study.fmt,"read",only_training)
    base,model,rows = study.fit()
    assert len(rows)==12 and model["sha256"]==study.fmt.digest(model["body"])
    assert model["body"]["parent_sha256"]==base["sha256"]
    assert model["body"]["extra_training_sha256"]==study.fmt.digest(rows)
    assert model["body"]["radius_m"]==pytest.approx(.125)
    assert model["body"]["gain"]==pytest.approx(base["body"]["gain"])
    assert study.separation(rows[0]["goal_m"],rows[0]["tool_m"],rows)["goal_m"]==0


def test_reused_request_support_and_stationary_gates():
    result = study.report()
    for name,case in result["rows"].items():
        assert min(case["new_training_gaps"].values())>.004
        assert all(r["status"]=="abstained" for r in case["frozen"].values())
        assert case["adapted"]["hull"]["status"]=="abstained"
        radial = case["adapted"]["radial"]
        assert radial["dynamic"] is None
        failed = {k for k,v in radial["endpoint"]["stationary"]["checks"].items() if not v}
        assert failed == ({"mass"} if name=="nominal" else set())
        assert radial["status"] == ("static_fail" if failed else "static_pass")
