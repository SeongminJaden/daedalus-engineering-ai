from copy import deepcopy
import json

import pytest

from projects.manipulator import embodiment_locking_collar_dataset as study


def test_exact_export_and_linked_denominators(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Archive-only export invoked simulation or inference")

    monkeypatch.setattr(study.experiment, "audit", forbidden)
    monkeypatch.setattr(study.experiment.cube, "extend", forbidden)
    monkeypatch.setattr(study.experiment.rail.edge, "execute", forbidden)
    data = study.export()
    assert study.encoded(data).encode() == study.ARCHIVE.read_bytes()
    assert study.validate(data) == dict(task_groups=1, episodes=2, executions=4, decisions=5, choices_without_candidate=2)
    decisions = data["decisions"]
    assert decisions["registered"]["episode_id"] == decisions["lighter_mass"]["episode_id"]
    assert decisions["lower_torque"]["score"]["reasons"] == ["mark_2_peak_requested_nm"]
    assert decisions["lower_stress"]["episode_id"] is decisions["lower_stress"]["score"] is None
    for episode in data["episodes"].values():
        first, second = episode["marks"]
        assert first["final_state_sha256"] == second["start_state_sha256"]
        assert all(m["policy_decision"]["branch"] == "frozen_radial" for m in (first, second))
        assert all(data["executions"][m["execution_id"]]["terminal_error_m"] < .001 for m in (first, second))


@pytest.mark.parametrize("target", ["training", "trace", "budget"])
def test_refuses_fabricated_labels_and_lineage(target):
    data = json.loads(study.ARCHIVE.read_bytes())
    if target == "training":
        data["training_permitted"] = True
    elif target == "trace":
        next(iter(data["executions"].values()))["trace_sha256"] = "0" * 64
    else:
        data["decisions"]["lower_torque"]["score"]["status"] = "eligible"
    with pytest.raises(ValueError, match="pinned"):
        study.validate(data)


def test_censored_and_blocked_control_has_no_execution():
    result = json.loads(study.experiment.ARCHIVE.read_bytes())
    case = deepcopy(next(iter(result["task"]["cases"].values())))
    a, b = case["modes"]["adapted"]["legs"]
    a.update(status="abstained", outcome=dict(status="abstained", request=a["outcome"]["request"],
             decision=dict(status="abstained", command_m=None), run=None))
    b.update(start=None, outcome=None, status="blocked")
    executions = {}
    episode = study.pack_episode(result["task"]["task_sha256"], case, case["identity"], executions)
    assert executions == {}
    assert [m["status"] for m in episode["marks"]] == ["abstained", "blocked"]
    assert all(m["execution_id"] is None and m["final_state_sha256"] is None for m in episode["marks"])
    assert episode["marks"][1]["request"] is None
    b["status"] = "passed"
    with pytest.raises(ValueError):
        study.pack_episode(result["task"]["task_sha256"], case, case["identity"], {})
