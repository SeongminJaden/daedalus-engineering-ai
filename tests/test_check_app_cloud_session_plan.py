import copy
import json
from pathlib import Path

import pytest

from scripts.check_app_cloud_session_plan import EVIDENCE, screen, timestamp

EXAMPLE = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-cloud-session-example-v1.json"
NOW = timestamp("2026-12-25T15:00:00+09:00")


def plan():
    return json.loads(EXAMPLE.read_text())


def test_example_is_blocked_and_costed():
    result = screen(plan(), NOW)
    assert result["status"] == "blocked" and not result["spending_authorized"]
    assert len(result["blockers"]) == len(EVIDENCE)
    assert result["estimate"]["total_with_tax_and_contingency_usd"] == "7.13"


def test_manual_review_is_never_spending_authorization():
    p = plan()
    p["evidence"] = dict.fromkeys(EVIDENCE, True)
    r = screen(p, NOW)
    assert r["status"] == "ready_for_manual_review" and r["spending_authorized"] is False
    p["budget_usd"] = "7.12"
    assert "budget_exceeded" in screen(p, NOW)["blockers"]


def test_expiry_shutdown_and_residual_costs():
    p = plan()
    p["evidence"] = dict.fromkeys(EVIDENCE, True)
    p["shutdown_minutes"] = 121
    p["residual_storage_hours"] = 730
    r = screen(p, timestamp("2026-12-26T00:00:00+09:00"))
    assert {"quote_not_current", "shutdown_outside_session", "budget_exceeded"} <= set(r["blockers"])
    p["residual_storage_usd_per_hour"] = None
    assert "cost_or_duration_unknown" in screen(p, NOW)["blockers"]


@pytest.mark.parametrize("value", ["NaN", "Infinity", -1, True, None])
def test_invalid_costs_fail_closed(value):
    p = plan()
    p["vm_usd_per_hour"] = value
    assert screen(p, NOW)["status"] == "blocked"


def test_timezone_required():
    with pytest.raises(ValueError, match="Timezone"):
        timestamp("2026-12-25T15:00:00")
