import json

import pytest

from scripts import workcell_jacket_placement_band as s


def test_two_opposing_point_constraints():
    # A span containing both 10 and 12 fails exactly for starts in [7,10].
    bands = s.partition(lambda a,b:2.5 if a<=10 and b>=12 else 3.,0,20)
    assert [x["status"] for x in bands]==["clear","unresolved","interference","unresolved","clear"]
    assert bands[2]["start_mm"]==pytest.approx(7,abs=.001)
    assert bands[2]["end_mm"]==pytest.approx(10,abs=.001)
    with pytest.raises(ValueError):
        s.partition(lambda a,b:3.,1,0)


def test_archive_containment_and_direct_samples():
    d = json.loads((s.DATA/"workcell-jacket-placement-band-v1.json").read_bytes())
    prior = json.loads((s.DATA/"workcell-jacket-witness-v1.json").read_bytes())
    assert len(d["source"]["bands"])==1 and d["source"]["bands"][0]["status"]=="clear"
    a,b = d["full_witness_start_mm"]
    assert a<505.51<b and b-a==pytest.approx(5-prior["cases"][1]["length_mm"])
    for key in ("source","export"):
        assert d[key]["sha256"]==prior["control"][key]["sha256"]
        bands = d[key]["bands"]
        assert all(x["end_mm"]==y["start_mm"] for x,y in zip(bands,bands[1:]))
        for row in d[key]["samples"]:
            band, = [r for r in bands if r["start_mm"]<row["start_mm"]<r["end_mm"]]
            assert band["status"]==("clear" if row["width_mm"]>s.WIDTH else "interference")
    assert bands[2]["start_mm"]<a<b<bands[2]["end_mm"]
