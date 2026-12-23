import json
from projects.manipulator import embodiment_arch_probe_stock_grid as grid


def test_regenerate_all_available_designs_and_verify_controls():
    data = grid.study()
    path = grid.fixed.bc.ROOT / "embodiment-arch-probe-stock-grid-v1.json"
    assert path.read_bytes() == (json.dumps(data,indent=2,allow_nan=False)+"\n").encode()
    assert len(data["cases"]) == len({c["design_sha256"] for c in data["cases"]}) == 9
    for c in data["cases"]:
        if c["forearm_change_m"] == .02:
            assert c["sites"] is c["seed_rad"] is c["nonadjacent_clear"] is None
            continue
        assert c["nonadjacent_clear"] == (c["height_mm"] == 171.5625)
        negative = c["sites"][-1]
        assert negative["pairs"] is None and negative["ik"]["position_status"] == "outside_reach_bound"
        for s in c["sites"][:2]:
            assert len(s["pairs"]) == 15 and s["ik"]["retarget_error_m"] < .0001
            assert sum(p["adjacent"] and p["common_volume_mm3"] > 0 for p in s["pairs"]) == 3
            assert all(p["distance_mm"] > 0 for p in s["pairs"] if not p["adjacent"]) == c["nonadjacent_clear"]
