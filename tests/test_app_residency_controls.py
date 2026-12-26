import pytest

from scripts import plan_app_residency_controls as plan


def test_budget_and_prerequisites():
    small = plan.plan(64, 2)["steps"]
    assert small[0]["status"] == "candidate_for_review"
    assert small[1]["status"] == "awaiting_prerequisites"
    assert small[2]["status"] == small[3]["status"] == "outside_modeled_budget"
    done = [small[0]["sha256"]]
    medium = plan.plan(128, 2, done)["steps"]
    assert medium[1]["status"] == "candidate_for_review"
    assert medium[2]["status"] == medium[3]["status"] == "outside_modeled_budget"
    large = plan.plan(256, 2, done)["steps"]
    assert large[1]["status"] == large[2]["status"] == "candidate_for_review"
    assert large[3]["status"] == "awaiting_prerequisites"
    assert plan.plan(256, 2)["submission_authorized"] is False


def test_unverified_completion_cannot_unlock():
    steps = plan.plan(256, 2)["steps"]
    result = plan.plan(256, 2, [steps[2]["sha256"]])
    assert result["steps"][2]["status"] == "unverified_prerequisite"
    assert result["steps"][3]["status"] == "awaiting_prerequisites"
    with pytest.raises(ValueError):
        plan.plan(256, 2, ["0"*64])
    with pytest.raises(ValueError):
        plan.plan(0, 2)
