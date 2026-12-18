import json

from scripts.workcell_edge_correlation import ROOT, decisions, study


def test_opposing_offsets_cancel_for_equal_edge_lengths():
    edge = dict(length_um=200000.,edge_turn_urad=0.,signed_errors_urad=[0.,30.])
    result = decisions([edge,edge], 5.)
    assert result["opposite"] == [0,0]
    assert result["same"] == [0,1]


def test_source_identity():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert not report["matches_web_400"]
    assert len(report["cases"]) == 13
    assert all(row["always_clear"] == 20 for row in report["cases"])


def test_correlated_export_margin():
    report = json.loads((ROOT/"workcell-edge-correlation-v1.json").read_bytes())
    original = json.loads((ROOT/"workcell-edge-pair-v1.json").read_bytes())
    for key in ("visual_sha256","collision_sha256","source_sha256"):
        assert original[key] == report[key]
    base = report["cases"][0]
    for row in report["cases"]:
        assert row["always_clear"] == 20
        changed = [g for g,i in row["choices"].items() if i != base["choices"][g]]
        if row["relation"]=="same" and row["endpoint_um"]<=-2:
            assert changed == ["3"]
            assert row["tray_minimum_um"]["3"] < .3
        else:
            assert not changed
            assert min(row["tray_minimum_um"].values()) > 1.3
