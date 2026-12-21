import json

import pytest

from scripts.workcell_diagonal_entry import ROOT, read, study


def test_entry_rejects_changed_input():
    with pytest.raises(ValueError, match="Unexpected input"):
        read("workcell-phase-octagon-v1.json", "0" * 64)


def test_first_contact_by_offset():
    result = study()
    assert result == json.loads((ROOT / "workcell-diagonal-entry-v1.json").read_bytes())
    rows = result["rows"]
    assert len({(r["node"], r["direction"], r["signed_distance_um"]) for r in rows}) == len(rows) == 32
    for r in rows:
        assert r["agrees_with_projection"]
        distance = abs(r["signed_distance_um"])
        if distance in (15, 16):
            assert r["first_contact_mm"] is None
        else:
            lo, hi = r["first_contact_mm"]
            assert 0 < hi - lo <= 1e-5
            assert .9979 < lo < hi < 1.
            assert (hi < .9985) == (distance == 19)
    assert [d["clear_then_blocked"] for d in result["depths"]] == [16, 16, 16, 0]
