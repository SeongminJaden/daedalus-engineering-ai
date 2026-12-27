import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_wall_indicator as study


@pytest.fixture(scope="module")
def report():
    archive=os.getenv("UPPER_WALL_INDICATOR_ARCHIVE")
    return json.loads(Path(archive).read_bytes()) if archive else study.audit()


def test_geometry_identity_and_same_fixture(report):
    prior=study.io.pinned(study.cap.NOMINAL)
    assert tuple(report["section_mm"])==study.SECTION and report["offset_um"]==10
    identity=report["identity"]
    before=prior["identity"]
    assert identity["arm_sha256"]!=before["arm_sha256"] and identity["mass_kg"]>before["mass_kg"]
    assert identity["mass_kg"]-before["mass_kg"]==pytest.approx(
        report["properties"]["beam"]["mass_kg"]-prior["properties"]["beam"]["mass_kg"])
    assert identity["arm_sha256"]==report["properties"]["design_sha256"]
    assert identity["drive"]==before["drive"] and identity["inertia_kg_m2"]==before["inertia_kg_m2"]
    assert report["task_protocol"]==dict(prior["task_protocol"],identity=identity)
    assert set(report["unobserved_upper_cells"])=={"original_relay","yaw_indicator","yaw_relay"}


def test_handoff_gates_and_task(report):
    prior=study.io.pinned(study.cap.NOMINAL)
    state=report["reset"]
    for name,ticks in (("movement",64),("hold",16)):
        run=report["phases"][name]["run"]
        study.prior.check_run(run,state,ticks,{prior["phases"][name]["run"]["trace_sha256"]})
        state,failed=study.yaw.gated_phase(run,name,report["task_protocol"]["caps"],report["identity"]["mass_kg"])
        assert failed==report["phases"][name]["failures"]==[]
    assert state==report["release"] and state!=prior["release"] and study.io.digest(state)==report["release_sha256"]
    result=report["result"]
    run=result["run"]
    study.prior.check_run(run,state,64,{prior["result"]["run"]["trace_sha256"]})
    metrics=result["assessment"]["metrics"]
    assert result["action"]["status"]=="issued" and result["assessment"]["passed"] and all(run["checks"].values())
    assert metrics["requested_nm"]==run["peak_requested_nm"] and metrics["stress_pa"]==run["stress_pa"]
    assert metrics["tracking_m"]==run["trace"][-1]["error_m"] and metrics["clipped"]==0


def test_refuse_nominal_state_substitution(report):
    prior=study.io.pinned(study.cap.NOMINAL)
    with pytest.raises(ValueError):
        study.prior.check_run(report["result"]["run"],prior["release"],64,set())
