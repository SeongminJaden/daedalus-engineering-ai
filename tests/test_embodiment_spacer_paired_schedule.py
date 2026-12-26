import copy
import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_spacer_paired_schedule as study


def test_regeneration():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()


def test_reference_identity_and_observed_handoffs():
    data=json.loads(study.ARCHIVE.read_bytes())
    control=study.source.radial.previous.pinned(study.spacer.ARCHIVE,study.CONTROL_SHA)
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,candidate in data["outcomes"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        baseline=control["outcomes"][wall]
        assert set(candidate["schedules"])=={"12","16","20"}
        passing=[]
        for ticks in (12,16,20):
            entry=candidate["schedules"][str(ticks)]
            if ticks==16:
                assert entry["legs"] is None and entry["source"]=="archive"
            legs=baseline["legs"] if ticks==16 else entry["legs"]
            status=entry["summary"]
            state=baseline["release"]
            observed=0
            for i,leg in enumerate(legs):
                assert leg["goal_m"]==baseline["legs"][i]["goal_m"]
                if state is None:
                    assert leg["status"]=="blocked" and leg["run"] is None and leg["policy"] is None
                else:
                    np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                if i==0:
                    assert leg["ik"]==baseline["legs"][0]["ik"]
                if leg["run"]:
                    assert leg["run"]["ticks"]==ticks and set(leg["gates"])==set(data["task_gates"])
                    observed+=leg["run"]["trace"][-1]["time_s"]
                state=study.control16.terminal(leg,state,ticks)
            assert status["completed"]==(state is not None)
            assert status["planned_s"]==2*ticks/32 and status["observed_s"]==observed
            if status["completed"]:
                passing.append(ticks)
        assert candidate["shortest_passing_ticks"]==min(passing,default=None)


def test_continuity_guard_and_blocked_suffix():
    control=study.source.radial.previous.pinned(study.spacer.ARCHIVE,study.CONTROL_SHA)["outcomes"]["3.9"]
    first,second=copy.deepcopy(control["legs"])
    second["start"]=control["release"]
    with pytest.raises(ValueError,match="Discontinuous"):
        study.summarize([first,second],control["release"],16)
    first["status"]="failed"
    first["gates"]["tracking"]=False
    blocked=dict(status="blocked",start=None,run=None,gates=None)
    summary=study.summarize([first,blocked],control["release"],16)
    assert summary["observed_s"]==.5 and summary["errors_mm"][1] is None
    assert summary["failures"][0]["gates"]==["tracking"]
