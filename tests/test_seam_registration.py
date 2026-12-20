import json

from scripts.replay_seam_bundle import ROOT
from scripts.seam_registration import study
from scripts.workcell_seam_diagnostics import study as export


def test_registration_controls(tmp_path):
    target = tmp_path / "controls"
    export(target)
    report = study(target)
    assert report == json.loads((ROOT / "workcell-seam-registration-v1.json").read_bytes())
    rows = report["results"]
    assert len({(r["view"], r["axis"], r["offset_um"]) for r in rows}) == len(rows) == 124
    for axis, alarms, flags, paired in (("aligned", 0, 4, 4), ("x", 12, 22, 40),
                                       ("z", 4, 30, 40), ("depth", 24, 32, 16)):
        group = [r for r in rows if r["axis"] == axis]
        assert sum(r["false_alarm"] for r in group) == alarms
        assert sum(r["gap_flag"] for r in group) == flags
        assert sum(r["paired_peak"] >= report["threshold"] for r in group) == paired
    for row in rows:
        if row["axis"] == "depth" and abs(row["offset_um"]) > report["near_depth_um"]:
            assert row["zero_peak"] == row["gap_peak"] == 1
            assert row["paired_peak"] == 0
