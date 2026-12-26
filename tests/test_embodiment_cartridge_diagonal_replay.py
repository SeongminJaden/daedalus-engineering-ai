import json
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cartridge_diagonal_replay
    return embodiment_cartridge_diagonal_replay


def test_refuse_changed_command(study):
    archive = study.io.pinned(study.ADAPTER)
    donor = study.io.pinned(study.source.NOMINAL)
    archive["fresh_authored"][1]["adapted"]["command_m"][2] += .001
    with pytest.raises(ValueError, match="command"):
        study.requests(archive, donor)


def test_mark_pairing_and_measured_limits(study):
    path = os.getenv("CARTRIDGE_REPLAY_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    m1, m2 = (trial["modes"] for trial in d["trials"])
    assert m1["parent"]["execution_key"] == m1["adapted"]["execution_key"]
    assert m2["parent"]["status"] == "abstained" and m2["parent"]["execution_key"] is None
    assert d["unique_rollouts"] == len(d["executions"]) == 2
    assert d["counts"]["parent"]["executed"] == 1
    assert d["counts"]["adapted"]["executed"] == 2
    assert d["protocol_sha256"] == study.io.digest(d["protocol"])
    for key, e in d["executions"].items():
        assert key == study.io.digest([d["protocol"], e["goal_m"], e["command_m"]])
        run = e["run"]
        assert all(run["trace"][0][k] == v for k, v in d["start"].items())
        assert study.io.digest(run["trace"]) == run["trace_sha256"]
        assert run["trace"][-1]["tick"] == 16
        torque = max(abs(t) for row in run["trace"] if row["command"] for t in row["command"]["requested_nm"])
        stress = max(row["stress_pa"] for row in run["beam"])
        assert torque == run["peak_requested_nm"] and stress == run["stress_pa"]
        passed = all(run["checks"].values()) and torque <= d["protocol"]["caps"]["requested_torque_nm"] and stress <= d["protocol"]["caps"]["stress_pa"] and d["protocol"]["design"]["mass_kg"] <= d["protocol"]["caps"]["mass_kg"]
        assert (e["status"] == "passed") == passed
