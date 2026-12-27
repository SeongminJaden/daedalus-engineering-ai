import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_wall_yaw_indicator as study


@pytest.fixture(scope="module")
def record():
    path=os.getenv("UPPER_WALL_YAW_INDICATOR_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_changed_reset_and_preserved_reference(record):
    plant,contrast=map(study.io.pinned,(study.prior.UPPER,study.lower.YAW))
    assert record["identity"]==plant["identity"] and record["task_protocol"]==plant["task_protocol"]
    assert record["reset"]==contrast["reset"] and record["reset"]!=plant["reset"]
    state=record["reset"]
    for phase,ticks in (("movement",64),("hold",16)):
        run=record["phases"][phase]["run"]
        other=contrast["phases"][phase]["run"]
        study.prior.upper.prior.check_run(run,state,ticks,{other["trace_sha256"],plant["phases"][phase]["run"]["trace_sha256"]})
        assert run["source_reference_sha256"]==other["source_reference_sha256"]
        state,fail=study.yaw.gated_phase(run,phase,plant["task_protocol"]["caps"],plant["identity"]["mass_kg"])
        assert fail==record["phases"][phase]["failures"]==[] and record["phases"][phase]["released"]
    assert state==record["release"] and study.io.digest(state)==record["release_sha256"]
    assert all(state!=d["release"] for d in (plant,contrast))


def test_frozen_request_and_actual_start(record):
    run=record["result"]["run"]
    previous=study.io.pinned(study.prior.UPPER)
    study.prior.upper.prior.check_run(run,record["release"],64,{previous["result"]["run"]["trace_sha256"]})
    with pytest.raises(ValueError):
        study.prior.upper.prior.check_run(run,previous["release"],64,set())
    a=record["result"]["assessment"]
    assert a["goal_m"]==record["task_protocol"]["goal_m"] and a["passed"] and all(run["checks"].values())
    assert a["metrics"]["requested_nm"]==run["peak_requested_nm"] and a["metrics"]["stress_pa"]==run["stress_pa"]
    assert a["metrics"]["tracking_m"]==run["trace"][-1]["error_m"] and a["metrics"]["clipped"]==0
    assert record["unobserved_upper_cells"]==["yaw_relay"]
