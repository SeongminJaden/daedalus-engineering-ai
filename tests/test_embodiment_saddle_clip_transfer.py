import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_saddle_clip_transfer as study


def test_deterministic_paired_execution():
    text=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)
    assert (text+"\n").encode()==study.ARCHIVE.read_bytes()


def test_fixed_family_and_release_bindings():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert d["task"]["goals_mm"]==[[453,184,35],[444,177,41]]
    pin=study.source.radial.previous.pinned
    corrected=pin(study.corrected.ARCHIVE,d["corrected_release_sha256"])
    nominal=pin(study.rivet.ARCHIVE,d["nominal_commission_sha256"])["cases"]["4.0"]
    assert corrected["release"]!=nominal["release"]
    assert d["outcomes"]["3.9"]["release"]==study.corrected_route.validated_release(corrected)
    assert d["outcomes"]["4.0"]["release"]==study.loaded_source.release(nominal,corrected["folded_start"])
    with pytest.raises(ValueError):
        study.control16.terminal(d["outcomes"]["3.9"]["legs"][0],nominal["release"],16)


def test_complete_denominator_and_gated_requests():
    d=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    assert len(d["outcomes"])==2
    for wall,case in d["outcomes"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        state=case["release"]
        for xyz,row in zip(d["task"]["goals_mm"],case["legs"],strict=True):
            assert row["goal_m"]==[v/1000 for v in xyz]
            if state is None:
                assert row["status"]=="blocked" and row["run"] is row["policy"] is row["ik"] is None
            else:
                np.testing.assert_array_equal(row["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                nearest=min(min(p.values()) for p in row["training_separation"].values())
                if nearest < d["minimum_training_separation_m"]:
                    assert row["status"]=="excluded" and row["policy"] is None
                if row["status"] in {"abstained","excluded"}:
                    assert row["run"] is row["ik"] is None
                if row["run"]:
                    assert sorted(row["gates"])==d["task_gates"]
                    assert row["status"]==("passed" if all(row["gates"].values()) else "failed")
            state=study.control16.terminal(row,state,16)
        assert case["completed"]==(state is not None)
