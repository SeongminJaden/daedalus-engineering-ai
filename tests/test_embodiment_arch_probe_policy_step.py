import json
import pytest
from projects.manipulator import embodiment_arch_probe_policy_step as model


def test_archived_domain_gate_prevents_all_out_of_support_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Policy inference reached despite outside-hull displacement")
    monkeypatch.setattr(model.clone,"infer",forbidden)
    data = model.study()
    archive = model.clone.bc.ROOT / "embodiment-arch-probe-policy-step-v1.json"
    assert archive.read_bytes() == (json.dumps(data,indent=2,allow_nan=False)+"\n").encode()
    assert len(data["cases"]) == 9
    for c in data["cases"]:
        if c["forearm_change_m"] > 0:
            assert c["sites"] is None
            continue
        assert len(c["seed_stock_pairs"]) == 15
        assert all(p["distance_mm"] > 0 for p in c["seed_stock_pairs"] if not p["adjacent"]) == (c["height_mm"]==171.5625)
        assert len(c["sites"]) == 3
        for site in c["sites"]:
            assert site["status"] == "abstained" and site["pairs"] is None and site["response"] is None
            assert site["max_signed_facet_distance_m"] > data["hull_tolerance_m"]
        probe = c["sites"][1]
        assert probe["goal_m"] == [.455,.186,.032] and probe["direct_ik_error_m"] < .0001
        assert c["sites"][2]["direct_ik_status"] == "outside_reach_bound"
