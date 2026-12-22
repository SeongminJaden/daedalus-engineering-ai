import json
import pytest

from projects.manipulator import embodiment_arch_trace_demo as demo
from projects.manipulator import embodiment_frozen_clone_adapter as adapter


def test_example_and_independent_arch_policy_caller():
    archived = json.loads((adapter.ROOT/"embodiment-frozen-clone-adapter-v1.json").read_text())
    assert archived == adapter.example()
    assert not archived["source_ik_success"]
    source = demo.family.base.retime.policy.segments.load(*demo.SOURCE)
    count = 0
    for group in source["groups"]:
        for variant in group["variants"].values():
            for row in variant["rows"]:
                request = adapter.make_request(row["observed_m"],row["goal_m"])
                result = adapter.infer(request)
                assert result == adapter.infer(request)
                assert result["command_target_xyz_m"] == row["command_m"]
                count += 1
    assert count == 80


@pytest.mark.parametrize("invalid",[[True,0,0],[0,0],[float("nan"),0,0],[float("inf"),0,0],[[0],0,0],["1",2,3]])
def test_invalid_even_with_new_request_digest(invalid):
    request = adapter.make_request([0.,0.,0.],[1.,1.,1.])
    request["tool_xyz"] = invalid
    del request["request_sha256"]
    request["request_sha256"] = adapter.bc._digest(request)
    with pytest.raises(ValueError):
        adapter.infer(request)


def test_mutated_request_contract_and_checkpoint(tmp_path):
    request = adapter.make_request([0.,0.,0.],[1.,1.,1.])
    request["goal_xyz"][0] = .5
    with pytest.raises(ValueError,match="request"):
        adapter.infer(request)
    request["contract_sha256"] = "0"*64
    del request["request_sha256"]
    request["request_sha256"] = adapter.bc._digest(request)
    with pytest.raises(ValueError,match="request"):
        adapter.infer(request)
    cp = json.loads((adapter.ROOT/adapter.bc.CHECKPOINT).read_bytes())
    cp["weights"][0][0] += .001
    cp.pop("content_sha256")
    cp = adapter.bc.seal(cp)
    path = tmp_path/"modified.json"
    path.write_text(json.dumps(cp))
    with pytest.raises(ValueError,match="checkpoint file"):
        adapter.contract(path)
