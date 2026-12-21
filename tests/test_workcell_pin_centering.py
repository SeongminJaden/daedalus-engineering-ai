from hashlib import sha256
import json

import pytest

from scripts import workcell_pin_centering as model


def test_strict_contact_and_asymmetric_gap():
    assert model.solve(-5,5,3.5,3)["open_interval_mm"] is None
    row = model.solve(-5,4,3,2)
    assert row["open_interval_mm"]==[-1,0]
    assert row["margin_mm"]==.5 and row["center_shift_mm"]==-.5
    with pytest.raises(ValueError):
        model.solve(1,2,3,4)


def test_recover_shared_interval_from_parent_extrema():
    root = model.gap.fault.tilt.prior.ROOT
    doc = json.loads((root/"workcell-pin-centering-v1.json").read_bytes())
    raw = (root/"workcell-pin-aperture-v1.json").read_bytes()
    assert sha256(raw).hexdigest()==doc["parent_sha256"]==model.PARENT
    parent = json.loads(raw)
    for r in doc["cases"]:
        x = r["center_shift_mm"]
        for asset in ("source","export"):
            edges = [w for w in parent[asset] if w["width_mm"]==3]
            expected = min(w["edge_margin_mm"]+(3-r["width_mm"])/2+
                           (x if w["dx_mm"]<0 else -x) for w in edges)
            assert expected==pytest.approx(r[asset+"_margin_mm"],abs=1e-9)
        assert (r["open_interval_mm"] is not None)==(r["width_mm"]<doc["width_supremum_mm"])
        assert r["margin_mm"]>r["nominal_margin_mm"]
