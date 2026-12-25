import pytest
from scripts.check_web_budget import screen, settings_fingerprint

NOW = "2026-12-25T20:00:00+09:00"


def fixture():
    return dict(balance_verified=True, quote_verified=True, commitments_complete=True,
                balance_at=NOW, quote_at=NOW, balance_basis="posted_excluding_holds",
                input_sha256="a"*64, quote_input_sha256="a"*64,
                settings_sha256="b"*64, quote_settings_sha256="b"*64,
                run_id="synthetic-run", quote_run_id="synthetic-run", mode="routine", posted_balance="200",
                quoted_max="3", app_allocation="100", app_settled_total="5",
                web_critical_reserve="60", routine_daily_cap="5", transactions=[
                    dict(id="a", status="pending", track="app", credits="4", at=NOW),
                    dict(id="b", status="pending", track="routine", credits="2", at=NOW)])


def test_pending_counted_once_and_limits():
    r = screen(fixture(), NOW)
    assert r["status"] == "within_declared_limits"
    assert r["web_available"] == "103"
    assert r["app_uncommitted_reserve"] == "91"
    assert r["pending_total"] == "6"
    assert not r["spending_authorized"]


def test_reserves_and_daily_limits():
    record = fixture()
    record.update(quoted_max="4")
    assert "routine_daily_cap" in screen(record, NOW)["blockers"]
    record.update(posted_balance="105", quoted_max="3")
    assert "critical_reserve_protected" in screen(record, NOW)["blockers"]
    record["mode"] = "critical"
    assert screen(record, NOW)["status"] == "within_declared_limits"
    record["quoted_max"] = "9"
    assert "insufficient_web_funds" in screen(record, NOW)["blockers"]


def test_stale_unknown_and_duplicate():
    record = fixture()
    record.update(quote_verified=False, quote_at="2026-12-25T19:00:00+09:00")
    assert {"quote_verified", "stale_or_future_quote_at"} <= set(screen(record, NOW)["blockers"])
    record["transactions"].append(record["transactions"][0])
    with pytest.raises(ValueError, match="duplicate"):
        screen(record, NOW)
    with pytest.raises(ValueError):
        screen(dict(fixture(), quoted_max="NaN"), NOW)


def test_pending_previous_day_still_counts():
    record = fixture()
    record["transactions"][1]["at"] = "2026-12-24T23:59:00+09:00"
    assert screen(record, NOW)["routine_daily_committed"] == "2"

def test_quote_binding_and_duplicate_run():
    record = fixture()
    record["quote_run_id"] = "different"
    record["transactions"][1]["run_id"] = record["run_id"]
    assert {"quote_run_mismatch", "run_already_committed"} <= set(screen(record, NOW)["blockers"])


def test_quote_must_match_exact_input_and_settings():
    record = fixture()
    record.update(quote_input_sha256="c"*64, quote_settings_sha256="d"*64)
    assert {"quote_input_sha256_mismatch", "quote_settings_sha256_mismatch"} <= set(
        screen(record, NOW)["blockers"])
    record.pop("input_sha256")
    record.pop("quote_input_sha256")
    assert "invalid_input_sha256" in screen(record, NOW)["blockers"]


def test_settings_fingerprint_includes_options():
    assert settings_fingerprint({"preset": "balanced", "ratio": 0.5}) == settings_fingerprint(
        {"ratio": 0.5, "preset": "balanced"})
    assert settings_fingerprint({"preset": "balanced", "ratio": 0.5}) != settings_fingerprint(
        {"preset": "balanced", "ratio": 0.4})
    with pytest.raises(ValueError):
        settings_fingerprint({"ratio": float("nan")})


def test_declared_limits_cannot_weaken_user_policy():
    record = fixture()
    record.update(app_allocation="0", web_critical_reserve="0", routine_daily_cap="100")
    assert {"app_allocation_policy_mismatch", "critical_reserve_below_policy",
            "routine_cap_above_policy"} <= set(screen(record, NOW)["blockers"])
