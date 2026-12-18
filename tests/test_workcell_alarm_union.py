import json

import pytest

from scripts.workcell_alarm_union import combine, study
from scripts.workcell_reference_disk import ROOT


def test_overlap_and_scoring_are_independent():
    rows = [dict(target=k, alarm=k in "ab", either_blocked=k in "abc") for k in "abcd"]
    disk = dict(radius_um=5, always_clear=["d"], always_blocked=["b","c"], unresolved=["a"])
    first, = combine(rows, [disk])
    assert first["flagged"] == 3 and first["both"] == ["b"]
    for row in rows:
        row["either_blocked"] = not row["either_blocked"]
    second, = combine(rows[::-1], [disk])
    assert second["flagged"] == 3 and second["false_alarm"] == list("abc")
    assert second["false_clear"] == ["d"]
    with pytest.raises(ValueError, match="partition"):
        combine(rows, [dict(disk, unresolved=["a", "b"])])
    with pytest.raises(ValueError, match="Inconsistent"):
        combine(rows, [dict(disk, always_clear=["a"], unresolved=["d"])])


def test_source_and_shared_shift_retain_unresolved_cases():
    source = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert source["source"] == source["visual"]
    assert all(r["flagged"] == 0 for r in source["source"])
    assert [r["flagged"] for r in source["shared_shift"]] == [20,20,0,0,0]
    assert len(source["shared_shift"][2]["blocked_unresolved"]) == 20


def test_archived_alarms_cover_unique_targets():
    report = json.loads((ROOT/"workcell-alarm-union-v1.json").read_bytes())
    assert report["matches_web_400"]
    assert [r["flagged"] for r in report["visual"]] == [20,18,14,10,7]
    for row in report["visual"]:
        flagged = row["diagonal_only"] + row["reference_only"] + row["both"]
        assert len(flagged) == len(set(flagged)) == row["flagged"]
        assert len(set(flagged+row["unresolved"])) == 20
        assert not row["false_alarm"] and not row["false_clear"]
