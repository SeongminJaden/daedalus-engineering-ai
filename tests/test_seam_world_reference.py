import json

from scripts.seam_world_reference import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_reference_survives_index_changes_and_rejects_occlusion(tmp_path):
    target = tmp_path / "controls"
    export(target)
    report = study(target)
    assert report == json.loads((ROOT / "workcell-seam-world-reference-v1.json").read_bytes())
    assert len(set(report["files"].values())) == 18
    for kind in ("split", "reversed", "occluded"):
        rows = [r for r in report["results"] if r["control"].startswith(kind+"/")]
        assert len(rows) == 12
        assert sum(r["raw_peak"] >= .25 for r in rows) == 4
        for row in rows:
            if kind == "occluded":
                assert row["reference_min"] == 0 and row["detected"] is None
            else:
                assert row["reference_min"] == 1
                assert row["detected"] == row["control"].endswith("-2000nm.glb")
