import json

from scripts.seam_camera_relative import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_origin_precision_and_undetected_signal_loss(tmp_path):
    target = tmp_path / "bundle"
    export(target)
    result = study(target)
    assert result == json.loads((ROOT / "workcell-seam-camera-relative-v1.json").read_bytes())
    assert len(result["cases"]) == 3
    for case in result["cases"]:
        large = case["translation_m"][0] == 64
        assert len(case["results"]) == 48
        assert sum(sum(x) for x in case["coincident_vertices"].values()) == (5 if large else 0)
        for row in case["results"]:
            if row["mode"] == "relative_first":
                assert row["peak_error"] == 0 and row["detected"] == row["expected"]
            elif not large:
                assert row["detected"] == row["expected"]
            elif row["mode"] == "both_first":
                assert row["valid"] and row["detected"] is False
            else:
                assert not row["valid"] and row["detected"] is None
