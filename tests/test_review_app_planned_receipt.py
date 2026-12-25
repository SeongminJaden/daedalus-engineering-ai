from scripts.review_app_planned_receipt import review
from tests.test_check_app_session_receipt import fixture as receipt_fixture
from tests.test_review_app_cloud_bundle import NOW, bundle


def inputs():
    b = bundle()
    b["schedule"]["sessions"][0]["plan"]["quote_max_usd"] = "8"
    r = receipt_fixture()
    r.update(session_id="a", host_id="synthetic-host", storage_id="disk-a", provider="azure",
             quote_reference="synthetic-quote", quoted_max_usd="8", started_at="2026-12-25T16:00:00+09:00",
             shutdown_deadline="2026-12-25T18:00:00+09:00", deallocated_at="2026-12-25T17:59:00+09:00")
    r["residual_resources"][0]["id"] = "disk-a"
    return b, r


def test_planned_receipt_matches_without_authorizing_spend():
    b, r = inputs()
    result = review(b, "a", r, NOW)
    assert result["status"] == "declared_closed" and not result["spending_authorized"]


def test_wrong_bindings_deadline_quote_and_inventory_block():
    b, r = inputs()
    r.update(provider="google_cloud", quote_reference="other", quoted_max_usd="9",
             shutdown_deadline="2026-12-25T18:01:00+09:00")
    r["residual_resources"][0]["id"] = "other-disk"
    blockers = set(review(b, "a", r, NOW)["blockers"])
    assert {"binding_mismatch:provider", "binding_mismatch:quote_reference", "quote_limit_mismatch",
            "outside_planned_shutdown_window", "planned_storage_not_in_inventory"} <= blockers


def test_missing_quote_or_unverified_plan_blocks():
    b, r = inputs()
    del b["schedule"]["sessions"][0]["plan"]["quote_max_usd"]
    b["hosts"][0]["evidence"]["host_approval"]["verified"] = False
    blockers = review(b, "a", r, NOW)["blockers"]
    assert "quote_limit_unverified" in blockers
    assert any("host_approval" in x for x in blockers)
