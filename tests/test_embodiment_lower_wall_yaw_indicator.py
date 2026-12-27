import copy
import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_lower_wall_yaw_indicator as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("LOWER_WALL_YAW_INDICATOR_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_actual_changed_plant_commissioning_and_handoff(report):
    low,parent=map(study.io.pinned,(study.LOW,study.RESET))
    state=parent["protocol"]["reset"]
    assert report["identity"]==low["identity"] and report["reset"]==state
    assert report["task_protocol"]==low["task_protocol"] and report["ticks"]==[64,16,64]
    for phase,ticks in (("movement",64),("hold",16)):
        record=report["phases"][phase]
        run=record["run"]
        study.check_run(run,state,ticks,{low["phases"][phase]["run"]["trace_sha256"]})
        state,failures=study.yaw.gated_phase(run,phase,low["task_protocol"]["caps"],low["identity"]["mass_kg"])
        assert failures==record["failures"]==[] and record["released"]
    assert state==report["release"] and study.io.digest(state)==report["release_sha256"]
    assert state!=low["release"] and all(state!=b["release"] for b in parent["rows"])
    task=report["result"]
    study.check_run(task["run"],state,64,{low["result"]["run"]["trace_sha256"]})
    assert task["assessment"]["trace_sha256"]==task["run"]["trace_sha256"]
    assert task["assessment"]["goal_m"]==parent["protocol"]["task_goal_m"]
    assert task["assessment"]["passed"] and task["run"]["clipped_commands"]==0 and all(task["run"]["checks"].values())
    assert task["assessment"]["metrics"]["stress_pa"]==task["run"]["stress_pa"]
    assert report["unobserved_lower_cells"]==["yaw_relay"]


def test_refuse_archive_reuse_or_modified_release(report):
    run=report["phases"]["movement"]["run"]
    with pytest.raises(ValueError):
        study.check_run(run,report["reset"],64,{run["trace_sha256"]})
    state=copy.deepcopy(report["reset"])
    state["q_rad"][0]=0.
    with pytest.raises(ValueError):
        study.check_run(run,state,64,set())
