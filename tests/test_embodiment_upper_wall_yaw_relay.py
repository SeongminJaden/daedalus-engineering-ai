import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_wall_yaw_relay as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("UPPER_WALL_YAW_RELAY_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_commission_parity_one_fixed_issued_task(report):
    yaw=study.io.pinned(study.YAW)
    old=study.io.pinned(study.lower.TARGET)
    state=yaw["reset"]
    for name,ticks in (("movement",64),("hold",16)):
        r=report["phases"][name]
        study.prior.upper.prior.check_run(r["run"],state,ticks,set())
        assert r["run"]["trace_sha256"]==yaw["phases"][name]["run"]["trace_sha256"]
        state,failed=study.indicator.yaw.gated_phase(r["run"],name,yaw["task_protocol"]["caps"],yaw["identity"]["mass_kg"])
        assert failed==r["failures"]==[] and r["released"]
    assert report["release"]==state==yaw["release"] and study.io.digest(state)==report["release_sha256"]
    p=report["registration"]["body"]
    assert len(p["candidates"])==1 and p["selected_goal_m"]==p["candidates"][0]["goal_m"]
    for k in ("selected_goal_m","rates_hz","ticks","payload_kg","caps","limits","model_sha256","history_sha256","training_exclusion_sha256"):
        assert p[k]==old["registration"]["body"][k]
    run=report["result"]["run"]
    study.prior.upper.prior.check_run(run,state,64,{yaw["result"]["run"]["trace_sha256"]})
    assert report["status"]=="issued" and report["result"]["assessment"]["passed"]
    assert run["clipped_commands"]==0 and all(run["checks"].values())
    assert report["result"]["assessment"]["metrics"]["stress_pa"]==run["stress_pa"]


def test_other_reset_cannot_supply_release_and_contrasts_match(report):
    original=study.io.pinned(study.indicator.CONTROL)
    with pytest.raises(ValueError):
        study.prior.lower.validate(report["result"],report["registration"],original,original["release"])
    nominal=study.io.pinned(study.lower.TARGET)
    default=study.io.pinned(study.relay.RESET)
    n,=[r for r in default["rows"] if r["wall_mm"]==3.60]
    c,=[r for r in nominal["rows"] if r["start"]["identity"]==n["identity"]]
    for k,v in report["change_from_nominal"].items():
        assert v==pytest.approx(report["result"]["assessment"]["metrics"][k]-c["assessment"]["metrics"][k])
