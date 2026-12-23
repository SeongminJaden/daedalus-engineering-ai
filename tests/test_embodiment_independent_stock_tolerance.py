from decimal import Decimal
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_independent_stock_tolerance as m


def test_zero_reproduction_and_checked_example():
    flat = m.evaluate(0,2,2,0)
    for c in flat["cases"]:
        assert c["qualifies"] == c["robust_qualifies"]
        assert Decimal(c["batch_stock_margin_mm"]) == Decimal(c["worst_stock_margin_mm"])
    file = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-stock-tolerance-v1.json"
    assert json.loads(file.read_text()) == m.evaluate(5,"1.8","2.2",2)


def test_equality_failure_required_site_and_invalid_inputs():
    exact = Decimal(m.evaluate(0,2,2,0)["cases"][0]["batch_stock_margin_mm"])
    assert m.evaluate(exact,2,2,0)["cases"][0]["robust_qualifies"]
    assert not m.evaluate(exact+Decimal(".00001"),2,2,0)["cases"][0]["robust_stock_fits"]
    short = m.evaluate(1,1,3,1,"all")["cases"][0]
    assert short["robust_stock_fits"] and not short["robust_qualifies"] and short["target_failures"][0]["required"]
    for args in [(1001,2,2,0),(0,3,2,0),(0,0,1,0),(0,2,2,-1),(0,2,float("nan"),1)]:
        with pytest.raises(ValueError):
            m.evaluate(*args)
