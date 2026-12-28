import json

import pytest

from scripts import workcell_rim_budget as study


def test_minimal_ray_counts_cover_all_possible_column_labels():
    result = study.report()
    assert result == json.loads((study.ROOT / "workcell-web-400-rim-budget.json").read_bytes())
    archive = json.loads((study.ROOT / "workcell-bore-phase-v1.json").read_bytes())["cases"]
    assert [r["total"] for r in result["cases"]] == [5120, 6144, 9216]
    for row in result["cases"]:
        assert all(sum(load) == row["total"] for load in row["by_frame"].values())
        for name, n in row["rays"].items():
            prefix, col = name.rsplit("-", 1)
            choices = [archive[f"{prefix}-{j}"] for j in range(9) if abs(int(col)-j) <= row["column_error"]]
            assert all(c[str(n)]["covered"] for c in choices)
            if n > 128:
                assert any(not c[str(n//2)]["covered"] for c in choices)


def test_unsupported_coverage_is_not_promoted():
    cases = json.loads((study.ROOT / "workcell-bore-phase-v1.json").read_bytes())["cases"]
    cases["bushing-1-3"]["512"]["covered"] = False
    with pytest.raises(ValueError):
        study.requirements(cases)
    with pytest.raises(ValueError):
        study.allocate({}, -1)
