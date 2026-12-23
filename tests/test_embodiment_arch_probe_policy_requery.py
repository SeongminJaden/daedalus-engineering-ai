import json
import numpy as np
from projects.manipulator import embodiment_arch_probe_policy_requery as model


def test_two_raw_calls_with_unchanged_goals_and_no_issued_response(monkeypatch):
    requests=[]
    infer=model.clone.infer
    def count(request):
        requests.append(request)
        return infer(request)
    monkeypatch.setattr(model.clone,"infer",count)
    d=model.study()
    path=model.clone.bc.ROOT/"embodiment-arch-probe-policy-requery-v1.json"
    assert path.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert len(requests)==len(d["rows"])==2
    for req,r in zip(requests,d["rows"],strict=True):
        assert req["goal_xyz"]==r["prior_request"]["goal_xyz"]
        assert req["tool_xyz"]!=r["prior_request"]["tool_xyz"]
        assert req["contract_sha256"]==r["prior_request"]["contract_sha256"]
        assert req["request_sha256"]==r["raw_response"]["request_sha256"]
        assert r["domain_decision"]=="abstain" and r["gated_response"] is None
        assert r["hull_facet_violation_m"]>d["hull_tolerance_m"]
        expected=np.subtract(req["goal_xyz"],req["tool_xyz"])@np.array(d["contract"]["weights"])
        assert expected.tolist()==r["raw_response"]["tool_delta_xyz_m"]
        assert r["raw_command_goal_error_m"]<r["observation_goal_error_m"]<r["raw_command_shift_m"]
