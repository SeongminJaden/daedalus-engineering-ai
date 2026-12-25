import hashlib
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_fourth_hold as study


def archived():
    return json.loads(study.ARCHIVE.read_bytes())


def test_byte_exact_regeneration():
    expected = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    assert expected.encode() == study.ARCHIVE.read_bytes()


def test_boundary_preserves_every_state_and_detects_reset():
    data = archived()
    original = study.parent.ARCHIVE.read_bytes()
    assert hashlib.sha256(original).hexdigest() == study.PARENT
    parent = json.loads(original)
    trace = data["trace"]
    control = parent["run"]["trace"]
    assert len(trace) == 73 and len(control) == 57
    assert trace[:56] == control[:56]
    assert all(trace[56][k] == v for k,v in control[56].items() if k != "command")
    assert trace[56]["command"] and control[56]["command"] is None
    assert all(row["reference_q_rad"] == parent["endpoint_q_rad"] for row in trace[56:])
    trace[56]["qd_rad_s"] = [0.] * 6
    with pytest.raises(ValueError, match="terminal state"):
        study.check_prefix(trace, control)


def test_deadlines_and_physical_gates():
    data = archived()
    paths = study.parent.source.suffix.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02),
                                          (40, 80, 4))
    assert [d["task_time_s"] for d in data["deadline_errors"]] == [5.25, 5.75, 6.25]
    for row in data["deadline_errors"]:
        tick = data["trace"][row["tick"]]
        xyz = forward_kinematics(arm,tick["q_rad"]).tool_position()
        assert row["error_m"] == pytest.approx(math.dist(xyz,data["goal_m"]), abs=1e-13)
    assert data["deadline_errors"][1]["error_m"] > data["limits"]["goal_limit_m"]
    assert data["checks"]["tracking"] == (data["deadline_errors"][2]["error_m"] <= data["limits"]["goal_limit_m"])
    assert data["checks"]["stress_pa"] == (data["metrics"]["peaks"]["stress_pa"]["stress_pa"] <= data["limits"]["stress_limit_pa"])
    assert data["passes"] == all(data["checks"].values())
    assert data["successor_runs"] == []
