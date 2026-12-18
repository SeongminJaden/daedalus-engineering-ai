import json

import pytest

from scripts.workcell_diagonal_swap import ROOT, compare, registration, study


def test_source_identity_and_witness_rejection():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    result = study(raw, candidate=True)
    for row in result["cases"]:
        assert row["source"] == row["visual"]
    scene = registration(raw, True)
    hit = result["cases"][0]["source"][0]["witness"]
    with pytest.raises(ValueError, match="target"):
        compare(scene,dict(hit, target="wrong"))
    with pytest.raises(ValueError, match="Contact"):
        compare(scene,dict(hit, shift_xz_um=[0.,0.]))


def test_same_translation_and_axis_recovers_target():
    original = json.loads((ROOT/"workcell-first-contact-v1.json").read_bytes())
    new = json.loads((ROOT/"workcell-diagonal-swap-v1.json").read_bytes())
    for key in ("source_sha256","visual_sha256","collision_sha256","diameter_mm"):
        assert original[key] == new[key]
    for old, row in zip(original["cases"],new["cases"],strict=True):
        for k in ("source","visual"):
            hit, = row[k]
            assert [hit["witness"]] == old[k]["witnesses"]
            assert hit["alternate_diagonal"] != hit["witness"]["diagonal"]
            assert hit["gained"] == [hit["witness"]["target"]] and hit["lost"] == []
            assert len(hit["tray_gaps"]) == 5
            worst = min(r["alternate_um"] for r in hit["tray_gaps"])
            assert worst > 0
            if k == "source":
                assert worst < .1
            else:
                assert worst == hit["alternate_gap_um"] == pytest.approx(3.728,abs=.001)
