from hashlib import sha256
import json

import numpy as np

from scripts import workcell_pin_backup as model


def test_all_gaps_and_shared_intervals():
    root = model.gap.fault.tilt.prior.ROOT
    parent = (root/"workcell-pin-centering-v1.json").read_bytes()
    doc = json.loads((root/"workcell-pin-backup-v1.json").read_bytes())
    assert doc["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    for width,nominal,shared,guarded in ((2.,23,23,23),(2.95,10,18,15),(3.,1,1,0)):
        rows = [r for r in doc["cases"] if r["width_mm"]==width]
        assert [r["left_roller"] for r in rows]==list(range(23))
        assert sum(r["nominal_margin_mm"]>0 for r in rows)==nominal
        assert sum(r["open_interval_mm"] is not None for r in rows)==shared
        assert sum(r["margin_mm"]>.010 for r in rows)==guarded
        ref = next(r for r in json.loads(parent)["cases"] if r["width_mm"]==width)
        assert rows[11]["margin_mm"]==ref["margin_mm"]
        for r in rows:
            edges = np.array([r["source_edges_mm"],r["export_edges_mm"]])
            offsets = edges-r["center_shift_mm"]
            assert abs(np.min(abs(offsets))-3.5-width/2-r["margin_mm"])<1e-10
