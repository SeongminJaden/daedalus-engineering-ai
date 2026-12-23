import json
import pytest
from projects.manipulator import embodiment_arch_probe_support_map as model


def test_reproduce_finite_map_and_check_inference_gate(monkeypatch):
    original = model.clone.infer
    calls = []
    def infer(request):
        calls.append(request)
        return original(request)
    monkeypatch.setattr(model.clone,"infer",infer)
    data = model.study()
    path = model.clone.bc.ROOT / "embodiment-arch-probe-support-map-v1.json"
    assert path.read_bytes() == (json.dumps(data,indent=2,allow_nan=False)+"\n").encode()
    evaluated = 0
    for c in data["cases"]:
        if c["sites"] is None:
            assert c["forearm_change_m"] == .02
            continue
        assert len(c["sites"]) == len({s["target_sha256"] for s in c["sites"]}) == 10
        for site in c["sites"]:
            if site["name"] == "unreachable_control":
                assert site["direct_ik"]["position_status"] == "outside_reach_bound"
                assert site["direct_stock"] is None
            else:
                assert site["direct_ik"]["position_status"] == "reached"
                assert len(site["direct_stock"]["pairs"]) == 15
            if site["status"] == "evaluated":
                evaluated += 1
                assert site["inside_training_displacement_hull"]
                assert site["increment"]["q_before_rad"] is not None
                assert len(site["policy_stock"]["pairs"]) == 15
            else:
                assert not site["inside_training_displacement_hull"]
                assert site["request"] is site["response"] is site["policy_stock"] is None
    assert 0 < evaluated == len(calls) < 54
