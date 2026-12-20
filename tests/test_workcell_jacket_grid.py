import json

import pytest

from scripts.workcell_jacket_grid import DATA, quantize, study


@pytest.mark.parametrize("pitch", [0, -1, float("nan"), float("inf")])
def test_invalid_pitch(pitch):
    with pytest.raises(ValueError):
        quantize(0,1,pitch)


def test_shifted_grid_against_brute_force():
    for pitch in (1,2,3,5,10):
        margins = []
        for i in range(100):
            origin = i*pitch/100
            row = quantize(-27,.8,pitch,origin)
            best = max((.8-abs(x+27),x) for x in (origin+j*pitch for j in range(-40,2)))
            assert row["command_um"] == pytest.approx(best[1])
            assert row["margin_um"] == pytest.approx(best[0])
            margins.append(row["margin_um"])
        assert min(margins) == pytest.approx(row["worst_origin_margin_um"])


def test_paired_archive_and_nonmonotone_zero_origin():
    result = study()
    assert json.loads((DATA/"workcell-jacket-grid-v1.json").read_bytes()) == result
    narrow, wide = result["cases"]
    rows = narrow["rows"]
    assert [r["side_margins_um"]["joint"]["export"] > 0 for r in rows] == [True,False,True,False,False]
    assert [r["pitch_um"] for r in rows if r["worst_origin_margin_um"] > 0] == [1]
    assert all(r["side_margins_um"]["source"]["export"] < 0 for r in rows)
    assert wide["continuous_margin_um"] < 0


def test_candidate_source_self_transfer():
    result = study(DATA/"complex-workcell-001.glb")
    assert "job" not in result
    assert result["source_sha256"] == result["candidate_sha256"]
    for case in result["cases"]:
        for row in case["rows"]:
            margins = row["side_margins_um"]["joint"]
            assert margins["candidate"] == pytest.approx(margins["source"])
            assert margins["candidate"] > 200
