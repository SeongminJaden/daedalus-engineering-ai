import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_spacer_disjoint_pair as study


def test_regeneration():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()


def test_next_disjoint_pair_and_unchanged_order():
    data=json.loads(study.ARCHIVE.read_bytes())
    prior=study.source.radial.previous.pinned(study.original_grid.ARCHIVE,study.FIRST_SHA)
    assert data["inherited_bank_sha256"]==prior["exclusions_sha256"]
    assert [row["pair_mm"] for row in data["roster"]]==[row["pair_mm"] for row in prior["roster"]]
    assert all(not row["eligible"] or earlier["eligible"]
               for row,earlier in zip(data["roster"],prior["roster"],strict=True))
    eligible=[row["pair_mm"] for row in data["roster"] if row["eligible"]]
    assert data["task"]["goals_mm"]==(eligible[0] if eligible else None)
    old=set(map(tuple,prior["task"]["goals_mm"]))
    assert all(not old.intersection(map(tuple,pair)) for pair in eligible)
    assert set(map(tuple,data["additional_exclusion_goals_m"]))=={tuple(v/1000 for v in p) for p in old}


def test_actual_handoff_and_training_guard():
    data=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,case in data["outcomes"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        state=case["release"]
        for goal,leg in zip(data["task"]["goals_mm"] or [],case["legs"],strict=True):
            assert leg["goal_m"]==[v/1000 for v in goal]
            if state is None:
                assert leg["status"]=="blocked" and leg["policy"] is leg["run"] is None
            else:
                tool=forward_kinematics(arm,state["q_rad"]).tool_position()
                np.testing.assert_array_equal(tool,leg["request"]["tool_xyz"])
                if leg["policy"]:
                    assert min(min(x.values()) for x in leg["training_separation"].values())>=data["minimum_training_separation_m"]
                    delta=np.subtract(leg["goal_m"],tool)
                    assert not np.any(np.all(np.isclose(data["additional_exclusion_displacements_m"],delta,atol=1e-12,rtol=0),axis=1))
            state=study.control16.terminal(leg,state,16)
        assert case["completed"]==(bool(data["task"]["goals_mm"]) and state is not None)
