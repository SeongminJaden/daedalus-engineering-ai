import json
import math
import pytest
from projects.manipulator import embodiment_radial_vertical_subgoals as study


def test_regeneration_and_each_issued_request():
    report=study.audit()
    assert (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for row in report["rows"]:
        assert row["tracking_error_m"] is None
        position=row["segments"][0]["start"]["xyz"]
        for segment in row["segments"]:
            assert segment["direct_decision"]["command_m"] is None
            assert segment["partition_count"]==3 and segment["status"]=="composed_exact_endpoint"
            for step in segment["steps"]:
                req=step["request"]
                assert req["tool_xyz"]==position
                radius=math.dist(position,req["goal_xyz"])
                assert report["support_m"][0]<=radius<=report["support_m"][1]
                assert radius==pytest.approx(.05/3)
                assert step["request_sha256"]==study.radial.bc._digest(req)
                position=step["decision"]["command_m"]
            assert position==segment["end"]["xyz"]==segment["terminal_command_m"]
            assert segment["steps"][-1]["reference_time_s"]==segment["end"]["t"]


def test_minimum_count_budget_and_tiny_remainder():
    support=[.008,.017]
    assert study.partition(0,support)==0
    assert study.partition(.007,support) is None
    assert study.partition(.018,support)==2
    assert study.partition(.008,support)==study.partition(.017,support)==1
    assert study.partition(.25,support) is None
    with pytest.raises(ValueError):
        study.partition(math.nan,support)


def test_never_snaps_command_to_subgoal_or_executes_blocked_suffix():
    model={"support_m":[.008,.017],"knots_m":[.008,.017],"gains":[.1,.1]}
    samples=[dict(xyz=[v,0.,0.],t=i*.7) for i,v in enumerate((0.,.05,.1))]
    first,second=study.compose(model,samples)
    assert first["status"]=="abstained_on_subgoal"
    assert first["steps"][1]["request"]["tool_xyz"]==first["steps"][0]["decision"]["command_m"]
    assert first["steps"][1]["decision"]["command_m"] is None
    assert second["status"]=="blocked_by_predecessor" and second["steps"]==[]
    first,second=study.compose(model,[samples[0],dict(xyz=[.01,0,0],t=.7),samples[2]])
    assert first["status"]=="command_endpoint_mismatch"
    assert first["terminal_command_m"]==[.001,0.,0.]
    assert second["direct_decision"] is None
