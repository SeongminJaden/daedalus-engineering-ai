import json
from pathlib import Path

import pytest

from scripts.workcell_probe_timestamps import detect, study


def test_duration_and_missing_middle():
    full = [(i*5.,True) for i in range(9)]
    assert detect(full) == dict(span=True,contiguous=True)
    assert detect(full[:4]+full[5:]) == dict(span=True,contiguous=False)
    assert detect(full[:4]+[(20.,False)]+full[5:]) == dict(span=True,contiguous=False)
    assert detect([]) == dict(span=False,contiguous=False)
    with pytest.raises(ValueError):
        detect([(1,True),(1,False)])


def test_interval_boundary_and_reset():
    samples = [(7*i,True) for i in range(7)]
    assert detect(samples)["contiguous"]
    assert not detect(samples[:-1]+[(42.001,True)])["contiguous"]
    assert detect([(0,False)]+[(t+1,hit) for t,hit in samples])["contiguous"]


def test_split_control_and_loss_counts():
    data = study()
    path = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-timestamps.json"
    assert json.loads(path.read_text()) == data
    for case in data["cases"]:
        assert case["clean_passes"]["span"] == data["phase_count"]
        assert case["loss_passes"]["span"] == case["loss_trials"]
        if case["clear_gap_ms"]:
            assert case["clean_passes"]["contiguous"] == case["loss_passes"]["contiguous"] == 0
        else:
            assert case["clean_passes"]["contiguous"] == data["phase_count"]
            assert 0 < case["loss_passes"]["contiguous"] < case["loss_trials"]
