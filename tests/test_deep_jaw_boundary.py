from fractions import Fraction as Q
import json

import numpy as np
import pytest

from scripts.deep_jaw_boundary import bracket, gate, study


def test_representable_equality_is_first_blocked_coordinate():
    lo,hi = bracket(Q(1,2))
    assert hi == .5
    assert np.nextafter(np.float32(lo),np.float32(np.inf)) == hi


def test_adjacent_world_coordinates_flip_both_routes(tmp_path):
    sources,gates = tmp_path/"sources",tmp_path/"gates"
    gate.compare.bundle(sources)
    gate.study(sources,gates)
    before = {p:p.read_bytes() for p in gates.iterdir()}
    report = study(gates)
    assert before == {p:p.read_bytes() for p in gates.iterdir()}
    assert report == json.loads((gate.compare.ROOT/"workcell-deep-jaw-boundary-v1.json").read_bytes())
    assert len(report["results"]) == 2
    for row in report["results"]:
        assert row["threshold_shift_nm"] == pytest.approx(30*row["width_um"])
        base,mid,lo,hi = row["trials"]
        assert base["fixed_clear"] and base["shift_nm"] == 0
        assert not mid["fixed_clear"] and mid["replanned_path_zx_m"]
        assert np.nextafter(np.float32(lo["edge_m"]),np.float32(np.inf)) == hi["edge_m"]
        assert lo["slack_nm"] > 0 > hi["slack_nm"]
        assert lo["replanned_path_zx_m"] and hi["replanned_path_zx_m"] is None
    (gates/"jaw-1um-50-50.glb").write_bytes(b"changed")
    with pytest.raises(ValueError):
        study(gates)
