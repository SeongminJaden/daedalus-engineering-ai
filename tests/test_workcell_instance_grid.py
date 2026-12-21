import json

from scripts.workcell_instance_grid import ROOT, study


def test_placement_order_changes_only_nonintegral_zero_origin_case():
    result = study()
    assert result == json.loads((ROOT / "workcell-instance-grid-v1.json").read_bytes())
    assert result["max_bushing_shift_um"] < .1
    assert len(result["pairs"]) == 8
    for pair in result["pairs"]:
        model = pair["prototype"]
        assert model["closed"] == 36
        expanded = set(pair["expanded_blocked"])
        local = set(model["blocked"])
        assert expanded - local == set(pair["blocked_only_world"])
        assert local - expanded == set(pair["blocked_only_prototype"])
        assert pair["world_clear"] == 36 - len(expanded)
        if model["pitch_um"] == 36 and model["phase"] == 0:
            assert len(expanded) == 20 and not local
            assert pair["expanded_min_gap_um"] < 0 < model["min_gap_um"]
        else:
            assert expanded == local
