import json

import numpy as np
import pytest

from scripts.workcell_shared_command import ROOT, STEP_UM, evaluate, study


def test_reject_command_past_centre():
    with pytest.raises(ValueError, match="radial segment"):
        evaluate(None, np.array([1e-6, 0.]), None, None, None, 1.01)


def test_shared_magnitudes_clear_and_are_minimal_on_grid():
    d = study()
    assert d == json.loads((ROOT / "workcell-shared-command-v1.json").read_bytes())
    for group, expected in [(15, 0.), (16, .02), (18, 2.02), (19, 3.02)]:
        cases = [r for r in d["rows"] if r["magnitude_um"] == group]
        assert len(cases) == 8
        assert {r["grouped"]["command_um"] for r in cases} == {expected}
        if expected:
            assert any(r.get("preceding", {}).get("contact_mm") for r in cases)
        for row in cases:
            assert row["independent_um"] <= expected
            assert row["single"]["command_um"] == 3.02
            if "preceding" in row:
                assert row["preceding"]["command_um"] == pytest.approx(expected - STEP_UM)
    total = d["total"]
    assert total["grouped"]["contacts"] == total["single"]["contacts"] == 0
    assert total["grouped"]["total_um"] - total["independent_total_um"] == pytest.approx(.29)
    assert total["single"]["total_um"] - total["grouped"]["total_um"] == pytest.approx(56.16)
    assert 0 < total["independent_min_slack_um"] < total["grouped"]["min_slack_um"]
