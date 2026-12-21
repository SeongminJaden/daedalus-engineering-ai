import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_behavior_clone_detour_stepped_rib as model


def test_seated_foot_and_connected_finite_cross_sections_inside_hub():
    p = model.local_solids(47.)
    assert -12.1 <= p["outer"][0] < p["outer"][1] < 0
    for part in ("inner_leg","connector","axis_leg"):
        assert all(abs(v) <= 10 for v in p[part])
    for lower,upper in (("outer","inner_leg"),("inner_leg","connector"),("connector","axis_leg")):
        a,b = p[lower], p[upper]
        assert a[3] == b[2]
        assert (min(a[1],b[1]) - max(a[0],b[0])) * 12 == 36
    assert p["axis_leg"][0] < 0 < p["axis_leg"][1] and p["axis_leg"][3] == 0


def test_regression_preserves_failures_and_replays_outer_margin():
    result = model.study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-stepped-rib-v1.json"
    assert result == json.loads(path.read_text())
    rows = [r for r in result["rows"] if r["cases"]]
    assert len(rows) == 3 and len(result["rows"]) == 9
    for row in rows:
        for case in row["cases"].values():
            assert case["baseline_wrist_outside"] == {"envelope_overlap":711}
            assert case["parts"]["outer"]["counts"] == {"separated":711}
            assert case["passes_sampled_external_and_mass"]
            assert case["additional_rib_mass_g"] == pytest.approx(.3888)
            assert case["residual_mass_g"] == pytest.approx(200-case["assembled_mass_g"])
