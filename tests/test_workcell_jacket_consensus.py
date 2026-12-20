import json

import pytest

from scripts import workcell_jacket_consensus as c


def test_two_distinct_pairs_do_not_bridge_unsupported_translations():
    agree,spans = c.consensus([0,40,80],[-.12,40,80.12],.03)
    assert not agree and len(spans)==2
    assert spans[0]==pytest.approx((-.06,-.06))
    assert spans[1]==pytest.approx((.06,.06))
    assert c.consensus([0,40,80],[0,41,82],.03)==(False,[])
    with pytest.raises(ValueError):
        c.consensus([0,40],[0,40],.03)


def test_offset_symmetry_and_consensus_coverage():
    data = c.study()
    assert data==json.loads((c.ROOT/"workcell-jacket-consensus-v1.json").read_bytes())
    baseline,*rows = data["cases"]
    assert baseline["three_rejected"]==baseline["pair_rejected"]==0
    for a,b in zip(rows[::2],rows[1::2]):
        assert a==dict(b,offset_mm=-b["offset_mm"])
        assert a["three_rejected"]>=a["pair_rejected"]
        assert a["consensus_missed_truth"]==0
    assert rows[0]["three_missed_truth"]==19
    assert rows[-1]["three_rejected"]==64
