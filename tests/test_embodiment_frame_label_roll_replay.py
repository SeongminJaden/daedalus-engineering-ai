import pytest
from projects.manipulator import embodiment_frame_label_roll_replay as study


def test_static_failure_blocks_and_witness_cannot_mask_failed_gate():
    doc=study.io.pinned(study.SOURCE)
    doc["admission"]["admitted"]=False
    assert study.target_for_shared_action(doc) is None
    doc["admission"]["admitted"]=True
    key=doc["rows"]["cube"]["radial"]["endpoint_id"]
    doc["endpoints"][key]["static"]["checks"]["stock"]=False
    with pytest.raises(ValueError,match="static"):
        study.target_for_shared_action(doc)


def test_disagreeing_commands_rejected():
    doc=study.io.pinned(study.SOURCE)
    doc["rows"]["cube"]["hull"]["command_m"][0]+=.01
    with pytest.raises(ValueError,match="actions differ"):
        study.target_for_shared_action(doc)


def test_exact_release_and_target_at_plant_boundary(monkeypatch):
    doc=study.io.pinned(study.SOURCE)
    class Verified(Exception):
        pass
    def inspect(arm,stock,state,target,goal,ticks,inertia,prep):
        assert study.io.digest(state)==doc["registration"]["start_sha256"]
        assert target==study.target_for_shared_action(doc)[1]
        assert ticks==32 and goal==doc["registration"]["goal_m"]
        raise Verified
    monkeypatch.setattr(study.seq.selection.timing,"movement",inspect)
    with pytest.raises(Verified):
        study.report()
