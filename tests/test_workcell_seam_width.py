import json

import pytest

from scripts.workcell_seam_width import ROOT, WIDTHS_UM, opening, study


def test_width_sweep_and_witnesses():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-width-v1.json").read_bytes())
    assert len(report["results"]) == 2 * len(WIDTHS_UM)
    coords = [(a, x) for a in report["roll_deg"] for x in report["scan_um"]]
    for row in report["results"]:
        assert all(abs(x-row["width_um"]) < .05 for x in row["decoded_um"])
        for result in row["layouts"].values():
            hits = result["hits"]
            assert len(hits) == report["views"] == 32
            assert result["detections"] == sum(n > 0 for n in hits)
            for label, positive in [("first_detection", True), ("first_miss", False)]:
                witness = next((dict(roll_deg=a, shift_um=x, hits=n)
                                for (a, x), n in zip(coords, hits) if (n > 0) == positive), None)
                assert result[label] == witness
            if row["width_um"] == 0:
                assert not any(hits)
            elif row["width_um"] >= 3:
                assert all(hits)


@pytest.mark.parametrize("width", [-1., float("inf"), float("nan")])
def test_invalid_width(width):
    with pytest.raises(ValueError, match="width"):
        opening(None, None, width)
