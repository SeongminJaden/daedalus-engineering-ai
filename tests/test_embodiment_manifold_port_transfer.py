import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_manifold_port_transfer as study


def test_exact_regeneration():
    text=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert text.encode()==study.ARCHIVE.read_bytes()


def test_new_authored_family_and_frozen_choice():
    d=json.loads(study.ARCHIVE.read_bytes())
    prior=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-spacer-third-payload-v1.json"),
                                            d["prior_transfer_sha256"])
    assert d["decision"]==prior["decision"]
    np.testing.assert_array_equal(d["goals_mm"],[[455,171,31],[465,171,36]])
    assert d["goals_mm"]==study.authored_goals() and min(d["minimum_prior_goal_distances_m"])>1e-12
    assert set(map(tuple,d["goals_mm"])).isdisjoint(map(tuple,prior["goals_mm"]))
    assert d["decision"]["body"]["choice"]=="4.0/16"


def test_achieved_queries_and_gate_outcomes():
    d=json.loads(study.ARCHIVE.read_bytes())
    baseline=study.source.radial.previous.pinned(study.payload_trial.ARCHIVE,d["commissioning_source_sha256"])
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,case in d["outcomes"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        state=baseline["outcomes"][wall]["release"]
        assert state==case["release"]
        for xyz,leg in zip(d["goals_mm"],case["legs"],strict=True):
            assert leg["goal_m"]==[v/1000 for v in xyz]
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is leg["policy"] is None
            else:
                np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                if leg["run"]:
                    assert min(min(v.values()) for v in leg["training_separation"].values())>=study.trial.SPEC["training_minimum_m"]
                    assert all(leg["gates"].values())==(leg["status"]=="passed")
            state=study.control16.terminal(leg,state,16)
        if not case["completed"]:
            assert d["heldout_scores"][wall+"/16"]["status"]!="feasible"
