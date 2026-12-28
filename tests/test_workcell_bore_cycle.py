import json

import pytest

from scripts import workcell_bore_cycle as study


def test_each_site_once_and_all_erasure_positions():
    root = study.inspection.entry.ROOT
    report = study.report()
    assert report == json.loads((root / "workcell-web-400-cycle.json").read_bytes())
    archive = json.loads((root / "workcell-web-400-inspection.json").read_bytes())
    for name, schedule in report["schedules"].items():
        assert sorted(sum(schedule, [])) == sorted(study.inspection.entry.ROSTER)
        for row, case in zip(report["rows"], archive["cases"], strict=True):
            outcome = row["delays"][name]
            if not case["blocked"]:
                assert outcome["intact"] is None and outcome["one_loss"] is None
                continue
            flags = [any(n in case["blocked"] for n in frame) for frame in schedule]
            for key, losses in (("intact", [-1]), ("one_loss", range(18))):
                times = [next(i+1 for i in range(18) if i != lost and flags[(i+start) % 9])
                         for start in range(9) for lost in losses]
                assert max(times) == outcome[key]


def test_reject_incomplete_sweep():
    with pytest.raises(ValueError):
        study.cycle([0, 2, 4, 6], 3)


def test_source_has_no_alarm():
    root = study.inspection.entry.ROOT
    digest = json.loads((root / "workcell-web-400.json").read_bytes())["geometry"]["source"]["sha256"]
    result = study.report((root / "complex-workcell-001.glb", digest))
    assert result["archive_sha256"] is None
    assert all(d["one_loss"] is None for row in result["rows"] for d in row["delays"].values())
