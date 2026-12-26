import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_spacer_third_payload as study


def test_deterministic_archive():
    text=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert text.encode()==study.ARCHIVE.read_bytes()


def test_selection_cannot_read_evaluation(monkeypatch):
    read=study.source.radial.previous.pinned
    def development_only(path,sha):
        assert sha==study.DECISION_SHA and path==study.design.ARCHIVE
        return read(path,sha)
    monkeypatch.setattr(study.source.radial.previous,"pinned",development_only)
    d=json.loads(study.ARCHIVE.read_bytes())
    assert study.freeze_decision()==d["decision"]
    assert d["decision"]["body"]["choice"]=="4.0/16"


def test_loaded_handoffs_and_global_stress_witnesses():
    d=json.loads(study.ARCHIVE.read_bytes())
    prep=study.source.radial.previous.pinned(study.payload_trial.ARCHIVE,study.HEAVY_SHA)
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,out in d["outcomes"].items():
        old=prep["outcomes"][wall]
        state=old["release"]
        assert state==out["release"]
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        runs=[old["movement"],old["hold"]]
        for xyz,leg in zip(d["goals_mm"],out["legs"],strict=True):
            assert leg["goal_m"]==[x/1000 for x in xyz]
            if state is not None:
                np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
            else:
                assert leg["status"]=="blocked" and leg["run"] is None
            if leg["run"]:
                runs.append(leg["run"])
            state=study.control16.terminal(leg,state,16)
        score=d["heldout_scores"][f"{wall}/16"]
        assert score["observed_peaks"]["stress_pa"]==max(b["stress_pa"] for run in runs for b in run["beam"])
        assert score["observed_peaks"]["requested_nm"]==max(run["peak_requested_nm"] for run in runs)
        assert d["other_schedules_unassessed"]==[20]
