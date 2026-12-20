import json

from scripts.seam_new_views import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_new_rolls_replay_and_separate_signal_failures(tmp_path):
    directory = tmp_path / "controls"
    export(directory)
    report = study(directory)
    assert report == json.loads((ROOT/"workcell-seam-new-views-v1.json").read_bytes())
    assert len(set(report["files"].values())) == 12
    assert report["counts"] == {"clear":66,"hit":6,"invalid_depth":24}
    rows = report["results"]
    assert len({(r["base"],r["roll_deg"],r["mode"],r["distance_m"]) for r in rows}) == len(rows) == 96
    assert {r["roll_deg"] for r in rows} == {13,51,109}
    for r in rows:
        if r["status"] == "invalid_depth":
            assert r["positive_missed"] is None
        else:
            assert r["flag"] == (r["peak"] >= .25)
            assert r["positive_missed"] == (r["positive_peak"] < .25)
    assert sum(r["positive_missed"] is True for r in rows) == 12
    assert sum(r["positive_missed"] and not r["flag"] for r in rows if r["positive_missed"] is not None) == 6
