from copy import deepcopy

import pytest

from scripts import select_complex_position_precision as study


def test_precision_choice_depends_on_source_and_metric_bound():
    report = study.load()
    one = study.select(report, 1.)
    assert list(one["selected_bits"].values()) == [14, 16] and one["common_bits"] == 16
    two = study.select(report, 2.)
    assert list(two["selected_bits"].values()) == [14, 14] and two["common_bits"] == 14
    assert study.select(report, .1)["common_bits"] is None


def test_missing_or_changed_evidence_never_passes():
    report = deepcopy(study.load())
    row = report["cases"][-1]
    row["summaries"].pop()
    result = study.select(report, 1.)
    assert result["common_bits"] is None
    assert result["scores"][row["source"]][16]["status"] == "unknown"
    report["cases"].append(report["cases"][0])
    with pytest.raises(ValueError, match="duplicate"):
        study.select(report, 1.)
    with pytest.raises(ValueError):
        study.select(study.load(), float("nan"))
