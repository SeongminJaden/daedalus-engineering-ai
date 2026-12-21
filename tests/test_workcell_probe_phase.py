import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_phase import OFFSETS, PARENT, sweep, probe


def test_single_witness_has_one_phase():
    lines = np.full((135,len(OFFSETS)),769.)
    lines[2,67] = 770.11
    row = dict(x_mm=510,lift_mm=.25,original={"gap_mm":-.01},corrected={"gap_mm":.2})
    assert sweep(lines,[row],4)["missed_x_mm_by_phase"] == [[510],[510],[510],[]]


def test_phase_subsets_and_aligned_control():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-phase.json").read_text())
    baseline = probe.archive("workcell-web-400-probe-rays.json",PARENT)
    assert data["parent_sha256"] == PARENT
    for case in ("source","export"):
        trials = data["cases"][case]
        for i,row in enumerate(trials):
            misses = row["missed_x_mm_by_phase"]
            assert len(misses)*row["rays_per_row"] == 128
            if i < 5:
                assert misses[0] == baseline["cases"][case][i+1]["original"]["missed_x_mm"]
            if case == "source":
                assert not any(misses)
            if i:
                previous = trials[i-1]["missed_x_mm_by_phase"]
                for phase,miss in enumerate(misses):
                    assert set(miss) == set(previous[phase]) & set(previous[phase+len(misses)])
    assert [list(map(len,c["missed_x_mm_by_phase"])) for c in trials[-3:]] == [[1,1,0,0],[0,0],[0]]
