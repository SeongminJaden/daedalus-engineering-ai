import json

import pytest

from scripts import quote_aeropyle_azure_trial as quote


def rates():
    return json.loads(quote.SNAPSHOT.read_text())["rates"]


def test_snapshot_and_budget():
    selected = quote.select(list(rates().values()))
    result = quote.estimate(selected)
    assert result["compute_usd"] == "72.798"
    assert result["estimated_usd"] == "99.3576"
    assert not result["spending_authorized"]
    assert not result["account_quote_verified"]


def test_ambiguous_or_non_linux_meter_rejected():
    rows = list(rates().values())
    with pytest.raises(ValueError):
        quote.select(rows + [rows[0]])
    with pytest.raises(ValueError):
        quote.select([dict(rows[0], productName="Windows"), rows[1]])
    with pytest.raises(ValueError):
        quote.select([dict(rows[0], retailPrice="NaN"), rows[1]])
    with pytest.raises(ValueError):
        quote.estimate(rates(), quarter_h=-1)
