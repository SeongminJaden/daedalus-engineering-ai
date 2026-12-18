import json

import numpy as np
import pytest

from scripts.workcell_first_contact import ROOT, first, registration, study


def test_source_identity_and_no_loss():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = study(raw, candidate=True)
    for row in report["cases"]:
        assert row["source"] == row["visual"]
    scene = registration(raw, True)
    clear = scene._replace(slack=np.full_like(scene.slack, 30.))
    result = first(clear, np.array([1e5,0.]), 1)
    assert result == dict(initially_clear=40, first_loss_um=None, witnesses=[])


def test_tied_facets_and_commands():
    scene = registration((ROOT/"complex-workcell-001.glb").read_bytes(), True)
    duplicate = scene._replace(slack=np.full((40,2), 5.), normals=np.array([[0.,1.],[0.,1.]]))
    result = first(duplicate, np.array([1e5,0.]), 1)
    assert len(result["witnesses"]) == 40
    assert all(r["faces"]==[0,1] for r in result["witnesses"])


def test_first_contact_matches_intervals_and_marker_labels():
    report = json.loads((ROOT/"workcell-first-contact-v1.json").read_bytes())
    paths = json.loads((ROOT/"workcell-translation-path-v1.json").read_bytes())
    roster = json.loads((ROOT/"workcell-marker-swap-v1.json").read_bytes())
    for key in ("source_sha256","visual_sha256","collision_sha256","diameter_mm"):
        assert report[key] == paths[key] == roster[key]
    for row, prior in zip(report["cases"], paths["cases"], strict=True):
        for k in ("source","visual"):
            witness, = row[k]["witnesses"]
            command = roster["rows"][witness["index"]]
            assert witness["target"] == command["target"]
            assert [f"bushing-{witness['tray']}-{i}" for i in witness["diagonal"]] == command["markers"]
            assert np.linalg.norm(witness["shift_xz_um"]) == pytest.approx(witness["distance_um"])
            first_loss = min(p["open_intervals_um"][0][1] for p in prior[k] if p["start_clear"])
            assert first_loss == row[k]["first_loss_um"] == witness["distance_um"]
            assert witness["faces"] == ([30] if row["sign"]<0 else [94])
