import json
from pathlib import Path

import pytest

from scripts.workcell_probe_abstain import classify, study


def test_hidden_break_and_missing_guard():
    assert classify([(i,True) for i in range(42)])=="dwell"
    assert classify([(i,True) for i in range(42) if i!=21])=="unknown"
    assert classify([(0,False),(20,True),(39,False)])=="short"
    assert classify([(0,False),(20,True)])=="unknown"
    assert classify([])=="unknown"
    with pytest.raises(ValueError):
        classify([(1,True),(1,False)])


def test_unknown_when_gap_can_fit_between_samples():
    full = [(i,True) for i in range(0,50,4)]
    interrupted = [(t,not 21<t<23) for t,_ in full]
    assert full==interrupted
    assert classify(interrupted)=="unknown"


def test_decisions_match_synthetic_truth_or_abstain():
    data = study()
    path = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-abstain.json"
    assert data==json.loads(path.read_text())
    for row in data["cases"]:
        valid = "short" if row["synthetic_gap_ms"] else "dwell"
        for group in ("complete","single_loss"):
            assert set(row[group])<={valid,"unknown"}
            if row["hz"]==1200:
                assert set(row[group])=={valid}
        assert sum(row["complete"].values())==256
    assert data["cases"][1]["previous_complete_accepts"]==128
