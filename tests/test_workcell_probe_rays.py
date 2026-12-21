import numpy as np
import pytest

from scripts.workcell_probe_rays import PARENT, archive, screen
import json
from pathlib import Path


def test_curvature_and_lift():
    lines = np.full((135,65),769.)
    row = dict(x_mm=577, lift_mm=.25, original={"gap_mm":-.01}, corrected={"gap_mm":.2})
    lines[69,48] = 770.12
    assert screen(lines,[row],16,0)["original"]["missed_x_mm"] == [577]
    lines[69,48] = 770.15
    hit = screen(lines,[row],16,0)["original"]["hits_x_dx_dz_vertical_gap_mm"]
    assert hit[0][:3] == [577,0,1.]
    assert hit[0][-1] == pytest.approx(783.6-np.sqrt(13.5**2-1)-770.15)
    lines[69,48] += .25
    with pytest.raises(ValueError, match="contradicts"):
        screen(lines,[row],16,0)


def test_contact_partition():
    prior = archive("workcell-web-400-probe-standoff.json", PARENT)
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-rays.json").read_text())
    assert data["parent_sha256"] == PARENT
    for case in ("source","export"):
        cases = data["cases"][case]
        for path in ("original","corrected"):
            truth = {r["x_mm"] for r in prior["cases"][case] if r[path]["gap_mm"] <= 0}
            for group in (cases[:6], cases[6:]):
                previous = truth
                for r in group:
                    missed = set(r[path]["missed_x_mm"])
                    hits = {h[0] for h in r[path]["hits_x_dx_dz_vertical_gap_mm"]}
                    assert missed <= previous and hits == truth - missed
                    previous = missed
                assert not previous
        if case == "export":
            assert [len(r["original"]["missed_x_mm"]) for r in cases] == [14,14,5,3,1,0,14,14,4,2,1,0]
