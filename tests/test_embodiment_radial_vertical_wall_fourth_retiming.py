import hashlib
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_fourth_retiming as study


def report():
    return json.loads(study.ARCHIVE.read_bytes())


def test_exact_regeneration():
    serialized = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert study.ARCHIVE.read_bytes() == (serialized + "\n").encode()


def test_preserves_handoff_endpoint_and_control():
    data = report()
    src_bytes = study.source.ARCHIVE.read_bytes()
    assert hashlib.sha256(src_bytes).hexdigest() == data["sources"][study.source.ARCHIVE.name]
    src = json.loads(src_bytes)
    for k in ("handoff", "model_sha256", "properties", "limits", "goal_m", "request", "decision"):
        assert data[k] == src[k]
    trace = data["run"]["trace"]
    assert all(trace[0][k] == v for k, v in src["handoff"].items())
    assert trace[-1]["reference_q_rad"] == src["result"]["run"]["trace"][-1]["reference_q_rad"]
    for k in ("metrics", "trace_sha256", "checks", "passes"):
        assert data["control"][k] == src["result"]["run"][k]


def test_independent_deadline_fk_and_gates():
    data = report()
    paths = study.source.suffix.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02),
                                          (40, 80, 4))
    run = data["run"]
    assert [s["tick"] for s in run["trace"]] == list(range(57))
    for tick, clock, field in ((40, 5.25, "old_deadline_error_m"), (56, 5.75, "revised_deadline_error_m")):
        row = run["trace"][tick]
        assert row["time_s"] + data["start_s"] == clock
        error = math.dist(forward_kinematics(arm, row["q_rad"]).tool_position(), data["goal_m"])
        assert data[field] == pytest.approx(error, abs=1e-13)
    limits = data["limits"]
    assert run["checks"]["tracking"] == (data["revised_deadline_error_m"] <= limits["goal_limit_m"])
    assert run["checks"]["stress_pa"] == (run["metrics"]["peaks"]["stress_pa"]["stress_pa"] <= limits["stress_limit_pa"])
    assert run["passes"] == all(run["checks"].values())
    assert data["successor_runs"] == []
