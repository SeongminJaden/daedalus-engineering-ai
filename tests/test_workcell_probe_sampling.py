import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_sampling import adjacent, study


def test_adversarial_missing_tick():
    for n in range(1,16):
        result = adjacent(n,100,100,0,1)
        worst = min(max((len(list(group)) for hit,group in
                         itertools.groupby(i!=skip for i in range(n)) if hit),default=0)
                    for skip in range(n))
        assert result["guaranteed_run"] == worst


def test_phase_integration_and_archived_bounds():
    data = study()
    assert data == json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-sampling.json").read_text())
    length = data["length_bounds_mm"][0]
    phase = (np.arange(4096)+.5)/4096
    for row in data["cases"]:
        for r in row["jitter_cases"]:
            times = (np.arange(30)[:,None]+phase)/r["hz"]
            hits = (times>=.0005)&(times<=length/r["speed_mm_s"]-.0005)
            fraction = np.mean(hits.sum(axis=0)>=5*(1+r["losses"]))
            assert fraction == pytest.approx(r["sufficient_phase_fraction"],abs=1/4096)
    assert adjacent(length,250,175,.5,1)["guaranteed_run"]==4
    assert adjacent(length,250,180,.5,1)["guaranteed_run"]==5


def test_order_reversing_jitter_rejected():
    with pytest.raises(ValueError):
        adjacent(1,250,200,2.5,0)
