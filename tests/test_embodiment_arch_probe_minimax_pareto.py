import json
from projects.manipulator import embodiment_arch_probe_minimax_pareto as model


def test_paired_pareto_audit_reproduces_and_covers_all_states():
    result = model.study()
    path = model.ROOT / "docs/physical_ai/embodiment-arch-probe-minimax-pareto-v1.json"
    assert path.read_bytes() == (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
    assert len(result["rows"]) == 72
    assert sum(result["counts"].values()) == 72
    for row in result["rows"]:
        assert row["relation"] in result["counts"]
        if row["relation"] == "tradeoff":
            assert row["nominal"]["worst_m"] != row["minimax"]["worst_m"]
            assert row["nominal"]["mean_m"] != row["minimax"]["mean_m"]


def test_pareto_dominance_is_strict_and_two_objective():
    assert model.dominates({"worst_m": 1, "mean_m": 2}, {"worst_m": 1, "mean_m": 3})
    assert not model.dominates({"worst_m": 1, "mean_m": 2}, {"worst_m": 1, "mean_m": 2})
    assert not model.dominates({"worst_m": 1, "mean_m": 3}, {"worst_m": 2, "mean_m": 2})
