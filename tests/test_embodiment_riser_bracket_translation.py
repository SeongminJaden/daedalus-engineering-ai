import json
import math

import pytest

from projects.manipulator.embodiment_riser_bracket_translation import common_translation, study
from projects.manipulator.embodiment_transfer_fixture import ROOT


def test_minimax_shift_hits_lower_bound_and_is_sign_correct():
    a, b = [85, -24, 5], [-15, -24, 5]
    shift, radius = common_translation([a, b])
    assert shift == [-35, 24, -5] and radius == 50
    for delta in ([0, 0, 0], [30, 0, 0], [0, 20, 5]):
        worst = max(math.hypot(*(x+y+z for x, y, z in zip(v, shift, delta))) for v in (a, b))
        assert (worst == radius) == (delta == [0, 0, 0])
        assert worst >= radius
    assert common_translation([a, a]) == ([-85, 24, -5], 0)
    with pytest.raises(ValueError):
        common_translation([a, [1, 2, math.nan]])


def test_six_traces_archive_and_both_limits():
    result = study()
    assert result == json.loads((ROOT / "embodiment-riser-bracket-translation-v1.json").read_text())
    rows = result["designs"]
    assert len({c["pose_sha256"] for r in rows for c in r["origin_cases"]}) == 6
    assert not any(r["frozen"]["qualifies"] for r in rows)
    assert [r["design"] for r in rows if r["translated"]["qualifies"]] == ["wall_594_estimator_592"]
    for row in rows:
        pos = row["translated"]["worst_position_um"]
        assert pos == pytest.approx(row["minimax_lower_bound_um"], abs=1e-12)
        assert row["frozen"]["worst_orientation_mrad"] == row["translated"]["worst_orientation_mrad"]
        if pos > 50:
            assert row["translated"]["failure_reasons"] == ["position", "orientation"]
