import json

import pytest

from projects.manipulator import embodiment_shim_adapter_exit_replay as replay


@pytest.fixture(scope="module")
def result():
    return replay.audit()


def test_exact_carried_state_and_command(result):
    src=replay.pinned(replay.adapter.ARCHIVE.with_name("embodiment-shim-carrier-transfer-v1.json"),replay.DONOR_SHA)
    entry,exit_leg=src["legs"]
    last=entry["run"]["trace"][-1]
    carried={k:last[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert carried==exit_leg["start"] and max(map(abs,carried["qd_rad_s"]))>0
    c=result["conditional_exit"]
    assert c["start_sha256"]==replay.adapter.dataset.digest(carried)
    assert c["command_identical_to_donor"] and c["command"]["command_m"]==exit_leg["policy"]["command_m"]
    assert c["full_run_sha256"]==replay.adapter.dataset.digest(exit_leg["run"])
    assert result["autonomous_executed_marks"]==0 and result["required_marks"]==2
    assert all(x["status"]=="abstained_outside_training_hull" for x in result["autonomous_entry"])
    assert result["autonomous_exit"]=="blocked_after_entry_abstention"


def test_independent_physical_witnesses(result):
    src=replay.pinned(replay.adapter.ARCHIVE.with_name("embodiment-shim-carrier-transfer-v1.json"),replay.DONOR_SHA)
    run=src["legs"][1]["run"]
    c=result["conditional_exit"]
    metrics=c["physical"]["metrics"]
    assert c["physical"]["status"]=="passed" and all(c["checks"].values())
    assert metrics["stress_pa"]==max(s["stress_pa"] for s in run["beam"])
    assert metrics["displacement_m"]==max(s["displacement_m"] for s in run["beam"])
    assert metrics["requested_nm"]==max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
    assert c["torque_margin_nm"]>0 and c["stress_margin_pa"]>0
    assert c["clipped_commands"]==0


def test_invalid_source_refused(tmp_path):
    altered=tmp_path/"modified.json"
    altered.write_text(json.dumps({"status":"passed"}))
    with pytest.raises(ValueError,match="Changed source"):
        replay.pinned(altered,replay.DONOR_SHA)
