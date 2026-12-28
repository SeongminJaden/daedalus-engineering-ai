from scripts.review_app_cloud_bundle import review
from tests.test_check_app_cloud_schedule import schedule
from tests.test_check_app_host_evidence import fixture
from scripts.check_app_cloud_session_plan import EVIDENCE

NOW = "2026-12-25T15:00:00+09:00"


def bundle():
    host = fixture()
    plan = schedule()
    for session in plan["sessions"]:
        session["host_id"] = host["host_id"]
        session["plan"]["evidence"] = dict.fromkeys(EVIDENCE, True)
        session["plan"].update(quote_host_id=host["host_id"], quote_provider=host["provider"],
                               quote_storage_id=session["storage_id"], quote_reference="synthetic-quote",
                               quote_max_usd="8")
    return dict(schema="daedalus.app_cloud_bundle.v1", hosts=[host], schedule=plan)


def test_complete_declarations_still_require_manual_review():
    result = review(bundle(), NOW)
    assert result["status"] == "ready_for_manual_review" and not result["spending_authorized"]


def test_mismatched_quote_and_expiring_host_evidence_block():
    b = bundle()
    b["schedule"]["sessions"][0]["plan"]["quote_storage_id"] = "other"
    b["hosts"][0]["evidence"]["billing"]["valid_until"] = "2026-12-25T17:00:00+09:00"
    result = review(b, NOW)
    assert result["status"] == "blocked"
    assert "a:quote_binding_unverified" in result["blockers"]
    assert "a:evidence_does_not_cover_session:billing" in result["blockers"]
    assert "b:start:expired:billing" in result["blockers"]


def test_missing_host_and_wrong_provider_block():
    b = bundle()
    b["schedule"]["sessions"][0]["host_id"] = "other"
    b["schedule"]["sessions"][1]["plan"]["quote_provider"] = "aws"
    result = review(b, NOW)
    assert {"a:unknown_host", "b:quote_binding_unverified"} <= set(result["blockers"])


def test_quoted_ceilings_fit_global_budget_even_when_estimates_fit():
    b = bundle()
    b["schedule"]["budget_usd"] = "15"
    result = review(b, NOW)
    assert result["total_usd"] == "14.26" and result["quoted_max_total_usd"] == "16"
    assert "quoted_schedule_budget_exceeded" in result["blockers"]
    b["schedule"]["sessions"][0]["plan"].pop("quote_max_usd")
    result = review(b, NOW)
    assert result["quoted_max_total_usd"] is None
    assert "a:quote_limit_unverified" in result["blockers"]


def test_lambda_remote_evidence_covers_entire_session():
    b = bundle()
    host = b["hosts"][0]
    host.update(provider="lambda", workflow="3dgs")
    host["hardware"]["vulkan_available"] = True
    for session in b["schedule"]["sessions"]:
        session["plan"]["quote_provider"] = "lambda"
    for key in ("remote_desktop", "license_return_plan", "remote_nvidia_vulkan"):
        host["evidence"][key] = dict(host["evidence"]["billing"], reference="synthetic:" + key)
    assert review(b, NOW)["status"] == "ready_for_manual_review"
    for key in ("remote_desktop", "license_return_plan", "remote_nvidia_vulkan"):
        host["evidence"][key]["valid_until"] = "2026-12-25T17:00:00+09:00"
        assert "a:evidence_does_not_cover_session:" + key in review(b, NOW)["blockers"]
