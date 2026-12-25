import json
import pytest
from projects.manipulator import embodiment_rail_wall_axis_choice as study


def test_reproduce_from_sealed_weights_and_design_specific_archives(monkeypatch):
    def forbidden(*args):
        pytest.fail("No fitting or duplicate physical execution")
    monkeypatch.setattr(study.axis, "fit", forbidden)
    execute = study.rail.edge.execute
    def abstentions_only(arm,state,goal,decision,*args):
        assert decision["command_m"] is None
        return execute(arm,state,goal,decision,*args)
    monkeypatch.setattr(study.rail.edge,"execute",abstentions_only)
    d = study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_choice_requires_both_issued_legs_and_combined_mass():
    d = json.loads(study.ARCHIVE.read_text())
    assert d["eligible_wall_mm_policy"] == [["3.5","axis"]]
    assert len({c["release_sha256"] for c in d["cases"].values()})==2
    for gauge,c in d["cases"].items():
        octant,axis = (c["policies"][n] for n in ("octant","axis"))
        assert [r["status"] for r in octant["legs"]]==["abstained","blocked"]
        assert all(r["trace_sha256"] is None for r in octant["legs"])
        assert all(r["reused_physics"] and all(r["checks"].values()) for r in axis["legs"])
        assert axis["summary"]==d["supervised_controls"][gauge]
        assert axis["summary"]["mass_pass"] == (gauge=="3.5")


def test_trace_reuse_rejects_wrong_state_command_or_corrupt_trace():
    d = json.loads(study.wall.ARCHIVE.read_text())
    row = d["candidate"]["legs"][0]
    cmd = row["outcome"]["decision"]["command_m"]
    assert study.same_execution(row,row["start"],row["goal_m"],cmd)
    assert not study.same_execution(row,{},row["goal_m"],cmd)
    assert not study.same_execution(row,row["start"],row["goal_m"],[0]*3)
    row["outcome"]["run"]["trace_sha256"]="invalid"
    with pytest.raises(ValueError,match="Invalid archived execution"):
        study.same_execution(row,row["start"],row["goal_m"],cmd)
