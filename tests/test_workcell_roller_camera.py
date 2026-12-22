import json

from scripts import workcell_roller_camera as model


def test_pivot_camera_and_owner_blind_spots():
    doc = json.loads((model.ROOT / "workcell-roller-camera-v1.json").read_text())
    assert model.study() == doc
    assert len(doc["cases"]) == 96
    assert not any(r["owner_change"] for r in doc["cases"])
    for angle in (.05, 1.):
        cases = [r for r in doc["cases"] if r["degrees"] == angle]
        clean = [r for r in cases if not r["wrong_pivot"]]
        assert len(clean) == 24
        assert all(not r["flagged"] and not r["misaligned"] and r["peak_depth_mm"] < .00001
                   for r in clean)
        bad = [r for r in cases if r["wrong_pivot"]]
        assert all(not r["flagged"] or r["misaligned"] for r in bad)
        assert sum(r["flagged"] for r in bad) == (12 if angle == .05 else 23)
        missed = [r["roller"] for r in bad if r["misaligned"] and not r["flagged"]]
        assert missed == (list(range(3, 12)) if angle == .05 else [])
