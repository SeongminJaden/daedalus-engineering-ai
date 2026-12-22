from copy import deepcopy

import pytest

from projects.manipulator import embodiment_arch_wrench_selection as decision
from projects.manipulator import embodiment_arch_wrench_torque as actuator


@pytest.fixture(scope="module")
def reports():
    return actuator.archive.study(), actuator.study([3.] * 6)


def test_threshold_equality_and_policy_specific_failures(reports):
    s, t = reports
    initial = decision.select(s, t, 50_000., [3.] * 6)
    assert initial["nondominated_feasible_walls_mm"] == [2, 3]
    thin_peak = initial["cases"][0]["peaks"]["peak_von_mises_pa"]
    assert decision.select(s, t, thin_peak, [3.] * 6)["cases"][0]["status"] == "feasible"
    modified = deepcopy(s)
    clone = next(c for c in modified["cases"] if c["wall_mm"] == 2 and c["policy"] == "clone")
    for r in clone["samples"][:2]:
        r["response"]["peak_von_mises_pa"] = thin_peak + 1
    result = decision.select(modified, t, thin_peak, [3.] * 6)
    assert result["nondominated_feasible_walls_mm"] == [3]
    assert [(f["policy"], f["knot"]) for f in result["cases"][0]["failures"]] == [("clone", 0), ("clone", 1)]


def test_missing_values_and_join_identity(reports):
    s, t = reports
    for stress, limits in ((None, [3.] * 6), (50000., [None] + [3.] * 5)):
        result = decision.select(s, t, stress, limits)
        assert all(r["status"] == "unassessed" for r in result["cases"])
        assert result["nondominated_feasible_walls_mm"] == []
    for field in ("q_rad", "design_sha256", "record_id"):
        altered = deepcopy(t)
        record = {"q_rad": altered["cases"][0]["samples"][0], "design_sha256": altered["cases"][0],
                  "record_id": altered}[field]
        record[field] = "wrong"
        with pytest.raises(ValueError, match="mismatch"):
            decision.select(s, altered)
