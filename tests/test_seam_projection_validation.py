import json

from scripts.seam_projection_validation import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_frozen_projection_matches_new_frames(tmp_path):
    path = tmp_path / "bundle"
    export(path)
    d = study(path)
    assert d == json.loads((ROOT/"workcell-seam-projection-validation-v1.json").read_bytes())
    assert len(set(d["files"].values())) == 12
    assert d["counts"] == dict(hit=44, correct_negative=12, invalid_depth=16)
    rows = d["results"]
    assert len({(r["base"],r["mode"],r["distance_m"],r["roll_deg"]) for r in rows}) == len(rows) == 72
    assert {(r["distance_m"],r["rotation_deg"]) for r in rows} == {(17,17),(37,43),(71,79)}
    for r in rows:
        if r["measured"] is None:
            assert r["status"] == "invalid_depth" and r["mode"] == "vertices_first"
        else:
            assert r["measured"] == r["predicted"]
            assert (r["status"] == "hit") == (r["measured"] >= .25)
        if r["mode"] == "relative_first":
            assert r["status"] == "hit"
