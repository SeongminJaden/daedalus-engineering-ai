import json

import numpy as np
import pytest

from scripts.encoder_phase_fraction import ROOT, SLOTS, partition, phase_counts


@pytest.mark.parametrize("offset", [0., .002, -.001])
def test_known_quarter_pitch_margin(offset):
    arcs = np.arange(SLOTS)[:,None]+[0.,.5]
    arcs[0,1] = .25+.75/128
    result = partition(arcs+offset)
    assert result["fraction_by_count"] == pytest.approx({"2048":.75,"2046":.25})
    assert result["deficit_fraction"] == pytest.approx(.25)
    for interval in result["intervals"]:
        phases = np.linspace(interval["start"],interval["end"],7)[1:-1]
        assert phase_counts(arcs+offset,128,offsets=phases)=={str(interval["count"]):5}


def test_uniform_phase_fractions_and_missed_failures():
    data = json.loads((ROOT/"encoder-web-615-phase.json").read_bytes())
    for row in data["rows"]:
        assert sum(row["fraction_by_count"].values()) == pytest.approx(1.)
        if row["scene"]=="source":
            assert row["deficit_fraction"]==0
    rows = {r["exposure_us"]:r for r in data["rows"] if r["scene"]=="job_615"}
    assert rows[4.39]["deficit_fraction"]==pytest.approx(.006684671)
    assert 0<rows[5.26]["fraction_by_count"]["2048"]<.001
    assert rows[5.27]["deficit_fraction"]==1
