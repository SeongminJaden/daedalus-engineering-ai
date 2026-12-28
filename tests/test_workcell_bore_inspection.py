import json
from math import prod

import pytest

from scripts import workcell_bore_inspection as study


def test_archive_and_layout_counts():
    result = study.report()
    assert result == json.loads((study.entry.ROOT / "workcell-web-400-inspection.json").read_bytes())
    for case in result["cases"]:
        layouts = case["layouts"]
        blocked = set(case["blocked"])
        available = [{j for j in range(9) if f"bushing-{i}-{j}" not in blocked} for i in range(4)]
        assert layouts["unrestricted"]["all_clear"] == prod(map(len, available))
        assert layouts["one_column"]["all_clear"] == len(set.intersection(*available))
        assert layouts["distinct_columns"]["total"] == 9*8*7*6
        if not blocked:
            assert all(r["false_clear"] == 0 for r in layouts.values())
    assert result["cases"][2]["layouts"]["distinct_columns"]["false_clear"] == 64


def test_invalid_or_missing_evidence():
    rows = json.loads((study.entry.ROOT / "workcell-bore-contacts-v1.json").read_bytes())["cases"]
    for cases in (rows[:-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            study.screen(cases, 100)
    with pytest.raises(ValueError):
        study.report((study.entry.ROOT / "complex-workcell-001.glb", "0"*64))


def test_source_control():
    path = study.entry.ROOT / "complex-workcell-001.glb"
    digest = json.loads((study.entry.ROOT / "workcell-bushing-collision-v1.json").read_bytes())["source_sha256"]
    result = study.report((path, digest))
    assert result["archive_sha256"] is None
    assert all(not row["blocked"] for row in result["cases"])
