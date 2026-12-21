from hashlib import sha256
import json
from pathlib import Path

import pytest

from scripts import workcell_bore_offset as model


def test_complement():
    assert model.complement([],1)==[(0,1)]
    assert model.complement([(0,1)],1)==[]
    assert model.complement([(.1,.4),(.6,.8)],1)==[(0,.1),(.4,.6),(.8,1)]


def test_registered_and_shifted_rims():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    data = json.loads((root/"workcell-bore-offset-v1.json").read_bytes())
    assert sha256((root/"workcell-bore-phase-v1.json").read_bytes()).hexdigest()==data["parent_sha256"]==model.PARENT
    lo,hi = data["contact_mm"]
    rows = {(r["offset_um"],r["heading_deg"]):r for r in data["cases"]}
    assert len(rows)==len(data["cases"])==33
    assert rows[0,0]["late"]["phase_fraction"]==0
    assert rows[10,315]["late"]["phase_fraction"]==pytest.approx(.0631,abs=.00005)
    assert rows[25,0]["late"]["phase_fraction"]==1
    for direction in ("early","late"):
        for row in rows.values():
            obs = row[direction]
            assert 0<=obs["phase_fraction"]<=1
            if obs["phase_fraction"]:
                assert 0<=obs["phase_deg"]<360/data["rays"]
                err = lo-obs["depth_mm"] if direction=="early" else obs["depth_mm"]-hi
                assert err==pytest.approx(obs["error_lower_mm"])
                assert err>.05
