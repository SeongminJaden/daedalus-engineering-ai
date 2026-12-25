from decimal import Decimal

import pytest

from scripts.estimate_app_azure_list_cost import estimate


def test_public_list_compute_only():
    r = estimate(120, [120]*4)
    assert Decimal(r["compute_usd"]) == Decimal("72.798")
    assert not r["live_account_quote_verified"] and not r["spending_authorized"]
    assert len(r["excluded_unknown"]) == 5
    assert Decimal(estimate(60, [30])["compute_usd"]) == Decimal("6.2535")


def test_duration_bounds():
    with pytest.raises(ValueError):
        estimate(121, [1])
    with pytest.raises(ValueError):
        estimate(1, [])
    with pytest.raises(ValueError):
        estimate(1, [-1])
