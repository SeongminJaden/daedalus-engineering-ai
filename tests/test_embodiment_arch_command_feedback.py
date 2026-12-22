import json
from copy import deepcopy

import pytest

from projects.manipulator import embodiment_arch_command_feedback as study


def test_reproduce_feedback_and_preserve_failed_command():
    data = json.loads((study.adapter.ROOT/"embodiment-arch-command-feedback-v1.json").read_text())
    assert study.study()==data
    valid = data["variants"]["both"]
    run = valid["run"]
    assert len(run["sites"])==4 and len(run["commands"])>1
    assert [s["time_s"] for s in run["sites"]]==[i*valid["segment_s"] for i in range(4)]
    assert run["max_elbow_residual_nm"] < 1e-8
    assert run["peaks"]["tip_displacement_m"]["tip_displacement_m"]>0
    assert run["peaks"]["peak_stress_pa"]["peak_stress_pa"]>0
    invalid = data["variants"]["unreachable_control"]
    assert invalid["timing"]["status"]=="missing_waypoint" and invalid["run"] is None
    assert [r["ik_success"] for r in invalid["calls"]]==[True,True,False,True]


def test_mutated_archived_command_rejected_before_simulation():
    src = study.family.base.retime.policy.segments.load(*study.lineage.SOURCE)
    route = deepcopy(src["groups"][0]["variants"]["both"])
    route["rows"][1]["command_m"][1]+=.0001
    arm = study.family.bc._changed_forearm_length(study.family.bc.build_arm(),.02)
    with pytest.raises(ValueError,match="Archived command"):
        study.evaluate(arm,route)
