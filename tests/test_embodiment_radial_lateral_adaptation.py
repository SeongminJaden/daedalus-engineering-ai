import copy
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_lateral_adaptation as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_training_only_and_predeclared_goals(report):
    dataset=report["training"]
    assert dataset["split"]=="train" and len(dataset["rows"])==16
    assert study.fit(dataset,report["adapted_model"]["base_sha256"])==report["adapted_model"]
    assert report["heldout_task"]["independent_sites_m"]==[[.451,.202,.021],[.470,.180,.032]]
    for change in ("split","row"):
        changed=copy.deepcopy(dataset)
        if change=="split":
            changed["split"]="held_out"
        else:
            changed["rows"][0]["goal_xyz"]=report["heldout_task"]["independent_sites_m"][0]
        with pytest.raises(ValueError,match="training"):
            study.fit(changed,report["adapted_model"]["base_sha256"])


def test_directional_boundary_and_frozen_parity(report):
    frozen=json.loads(study.source.radial.ARCHIVE.read_bytes())["model"]
    adapter=report["adapted_model"]
    for row in report["training"]["rows"]:
        pred=study.infer(frozen,adapter,row["tool_xyz"],row["goal_xyz"])
        assert pred["command_m"] is not None
    for xyz in ([0.,.025,0.],[0.,-.025,0.]):
        assert study.infer(frozen,adapter,[0.,0.,0.],xyz)["branch"]=="lateral_fit"
    assert study.infer(frozen,adapter,[0.,0.,0.],[.025,0.,0.])["command_m"] is None
    goal=[.010,0.,0.]
    before=study.source.radial.predict(frozen,[0.,0.,0.],goal)
    assert before["status"]=="issued"
    assert study.infer(frozen,adapter,[0.,0.,0.],goal)==dict(before,branch="frozen_radial")
    with pytest.raises(ValueError,match="base mismatch"):
        study.infer(dict(frozen,gains=[]),adapter,[0.,0.,0.],[0.,.025,0.])


def test_matched_requests_and_independent_fk(report):
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for width,case in report["evaluation"].items():
        robot=study.source.transfer.wall.section_arm(donor,(40,80,float(width)))
        for i,pair in enumerate(case["sites"]):
            original,adapted=pair["baseline"],pair["adapted"]
            assert original["request"]["tool_xyz"]==adapted["request"]["tool_xyz"]
            assert original["goal_m"]==adapted["goal_m"]==report["heldout_task"]["independent_sites_m"][i]
            for row in pair.values():
                if row["decision"]["command_m"] is None:
                    assert row["run"] is row["ik"] is None
                elif row["run"]:
                    end=row["run"]["terminal"]
                    assert math.dist(forward_kinematics(robot,end["q_rad"]).tool_position(),row["goal_m"])==pytest.approx(end["task_error_m"],abs=1e-13)
        assert report["development"][width]["execution"] is None
