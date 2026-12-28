from fractions import Fraction

import pytest

from projects.manipulator import embodiment_annular_batches as study


def phase(duration, integrals):
    return dict(duration_s=duration, integral_nm2_s=integrals+[0]*(6-len(integrals)))


def test_equal_opposing_axes_need_both_tasks_and_break_symmetric_tie():
    a,b = phase(2,[8,0]), phase(2,[0,8])
    assert study.best_counts(a,b,[1]*6,2) == (2,1)
    assert study.best_counts(a,b,[1]*6,3) == (Fraction(8,3),1)
    assert study.best_counts(a,b,[1]*6,4) == (2,2)
    assert study.best_counts(a,b,[0]*6,3) is None


def test_unequal_durations_use_active_time_not_count_weights():
    a,b = phase(1,[4,0]), phase(2,[0,8])
    assert study.best_counts(a,b,[1]*6,3) == (2,1)
    for size in (True,1,33,3.5):
        with pytest.raises(ValueError, match="Batch size"):
            study.best_counts(a,b,[1]*6,size)


def test_registered_budget_precision_and_continuous_lower_bound():
    d = study.report()
    scenario = d["scenarios"]["arc_and_precise_arbor"]
    original,tighter = [scenario["budgets"][k]["winners"] for k in ("original","tighter")]
    assert sum(bool(v) for v in original) == 24
    assert sum(bool(v) for v in tighter) == 12
    assert {v for v in original if v} == {"145.462_mm/segmented"}
    assert all(a or not b for a,b in zip(original,tighter))
    for row in d["options"].values():
        assert min(row["minimum_multiplier"]) >= row["continuous"]["minimum_multiplier"]-1e-14
        assert all(0 < i < n for i,n in zip(row["index_counts"],d["batch_sizes"]))
