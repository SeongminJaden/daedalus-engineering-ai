import json
import pytest
from projects.manipulator import embodiment_arch_force_uncertainty as u


def test_uncertainty_transition_and_exact_parent_control():
    original = json.loads(u.PARENT.read_text())
    zero = u.evaluate(0)
    assert zero["robust_frontier_mm"] == original["nondominated_feasible_walls_mm"]
    for before, after in zip(original["cases"], zero["cases"]):
        assert before["peaks"] == after["worst_case_peaks"]
        assert before["status"] == after["status"]
    assert u.evaluate(.10)["robust_frontier_mm"] == [3]
    result = u.evaluate(.12)
    assert result["robust_frontier_mm"] == []
    assert len(result["cases"][1]["failures"]) > 0
    for orig, robust in zip(original["cases"], result["cases"]):
        for k in orig["peaks"]:
            expected = orig["peaks"][k] * (1.12 if k == "max_tcp_displacement_m" else 1.)
            assert robust["worst_case_peaks"][k] == pytest.approx(expected)
    boundary = zero["cases"][1]["displacement_boundary_n"]
    assert u.evaluate(boundary-1)["robust_frontier_mm"] == [3]
    assert not u.evaluate(boundary-1+1e-10)["robust_frontier_mm"]


def test_missing_bound_invalid_values_and_changed_archive(tmp_path,monkeypatch):
    assert [r["status"] for r in u.evaluate()["cases"]] == ["failed", "unassessed"]
    for v in (-.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            u.evaluate(v)
    path = tmp_path/"altered.json"
    path.write_bytes(u.PARENT.read_bytes()+b" ")
    monkeypatch.setattr(u,"PARENT",path)
    with pytest.raises(ValueError,match="digest"):
        u.evaluate(0)
