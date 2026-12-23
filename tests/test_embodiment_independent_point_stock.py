from decimal import Decimal
import pytest
from projects.manipulator.embodiment_independent_point_stock import screen


def test_batch_and_targets_remain_separate():
    near = screen(1000,2,6,"shared_reachable")
    short, nominal = near["cases"]
    assert [r["max_complete_blanks"] for r in near["cases"]] == [6,5]
    assert short["qualifies"] and not nominal["qualifies"]
    assert all(c["target_set_reached"] and len(c["target_failures"])==1 for c in near["cases"])
    all_targets = screen(1000,2,6,"all")
    assert not any(c["qualifies"] for c in all_targets["cases"])
    assert all(c["target_failures"][0]["position_status"]=="outside_reach_bound" for c in all_targets["cases"])


def test_exact_fit_and_invalid_inputs():
    boundary = Decimal(screen(1000,2,6,"shared_reachable")["cases"][1]["minimum_usable_bar_mm"])
    assert screen(boundary,2,6,"shared_reachable")["cases"][1]["stock_fits"]
    assert not screen(boundary-Decimal(".00001"),2,6,"shared_reachable")["cases"][1]["stock_fits"]
    for args in [(0,1,1,"all"), (100,-1,1,"all"), (100,0,1.5,"all"), ("NaN",1,1,"all"),
                 (100,0,1,"unknown")]:
        with pytest.raises(ValueError):
            screen(*args)
