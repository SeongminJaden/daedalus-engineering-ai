import json
import numpy as np
import pytest

from scripts.workcell_edge_sidecar import decode, encode, study
from scripts.workcell_ring_center import ROOT


def test_round_trip_and_invalid_packets():
    ids = ("01"*32,"02"*32)
    delta = np.array([[1,-4],[9,-10],[0,2],[-25,33]])
    packet = encode(delta,7,*ids)
    assert len(packet)==81
    assert np.linalg.norm(decode(packet,*ids)-delta,axis=1).max()<=7/np.sqrt(2)
    for bad in (packet[:-1], packet[:72]+bytes([packet[72]^1])+packet[73:]):
        with pytest.raises(ValueError):
            decode(bad,*ids)
    with pytest.raises(ValueError):
        decode(packet,*ids[::-1])
    with pytest.raises(ValueError):
        encode(delta*10,1,*ids)


def test_bounded_rounding_preserves_source_decisions():
    doc = study()
    assert doc==json.loads((ROOT/"workcell-edge-sidecar-400.json").read_bytes())
    assert [r["step_um"] for r in doc["cases"] if r["below_sampled_margin"]]==[1,7]
    for r in doc["cases"]:
        assert r["max_error_um"]<=r["rounding_bound_um"]
        if r["below_sampled_margin"]:
            assert (r["rigid"],r["slip"],r["contacts"])==(24576,0,0)
    assert doc["cases"][3]["contacts"]==2
    assert doc["cases"][4]["contacts"]==1722
