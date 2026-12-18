import json

import numpy as np

from scripts import workcell_frame as frame


def test_fixed_pair_restores_all_source_commands():
    raw = (frame.ROOT/"complex-workcell-001.glb").read_bytes()
    report = frame.study(raw, candidate=True)
    for row in report["cases"]:
        assert row["source"] == row["visual"]
        methods = row["source"]["methods"]
        if not row["second_datum_z_error_um"]:
            assert methods["two_point"]["max_gap_change_um"] < 1e-8
        assert methods["translation_only"]["clear"] == (0 if row["angle_mrad"] else 40)


def test_third_datum_has_no_influence_on_estimate(monkeypatch):
    raw = (frame.ROOT/"complex-workcell-001.glb").read_bytes()
    before = frame.study(raw, candidate=True)["cases"][-1]["source"]
    monkeypatch.setattr(frame, "DATUM", frame.DATUM+np.array([[0,0],[0,0],[.8,.1]]))
    after = frame.study(raw, candidate=True)["cases"][-1]["source"]
    assert before["methods"] == after["methods"]
    assert after["third_datum_error_um"] > before["third_datum_error_um"]


def test_fit_residual_can_hide_a_large_clearance_change():
    report = json.loads((frame.ROOT/"workcell-frame-v1.json").read_bytes())
    prior = json.loads((frame.ROOT/"workcell-datum-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    for key in ("source", "visual"):
        row = report["cases"][-1][key]
        assert row["fit_marker_error_um"] < .005 and row["third_datum_error_um"] > 24
        assert row["methods"]["two_point"]["max_gap_change_um"] > 52
        assert row["methods"]["original"]["clear"] == prior["cases"][0][key]["raw"]["clear_commands"]
