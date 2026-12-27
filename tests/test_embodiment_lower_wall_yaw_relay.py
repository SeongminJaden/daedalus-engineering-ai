import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_lower_wall_yaw_relay as study


@pytest.fixture(scope="module")
def report():
    archive=os.getenv("LOWER_WALL_YAW_RELAY_ARCHIVE")
    return json.loads(Path(archive).read_bytes()) if archive else study.audit()


def test_own_hold_task_and_comparators(report):
    yaw,reset,low,nominal,original=map(study.io.pinned,(study.YAW,study.relay.RESET,study.indicator.LOW,
                                                       study.TARGET,study.indicator.PREVIOUS))
    release=study.release_from(yaw,reset,low)
    task=report["result"]
    run=task["run"]
    prior=yaw["result"]["run"]
    assert all(run["trace"][0][k]==v==prior["trace"][0][k] for k,v in release.items())
    assert run["trace"][0]["q_rad"]!=prior["trace"][-1]["q_rad"]
    assert run["ticks"]==64 and len(run["trace"])==65 and study.io.digest(run["trace"])==run["trace_sha256"]
    assert report["commission"]==[yaw["phases"][k]["run"]["trace_sha256"] for k in ("movement","hold")]
    p=report["registration"]["body"]
    assert len(p["candidates"])==1 and p["candidates"][0]["eligible"] and p["selected_goal_m"]==report["goal_m"]
    for k in ("model_sha256","history_sha256","training_exclusion_sha256","payload_kg","rates_hz","caps","limits","ticks","selected_goal_m"):
        assert p[k]==nominal["registration"]["body"][k]
    assert task["assessment"]["passed"] and all(run["checks"].values()) and run["clipped_commands"]==0
    nominal_id=next(r["identity"] for r in reset["rows"] if r["wall_mm"]==3.60)
    nominal_task=next(r for r in nominal["rows"] if r["start"]["identity"]==nominal_id)
    for k in study.lower.original.contrasts.METRICS:
        score=task["assessment"]["metrics"][k]
        assert report["change_from_nominal"][k]==pytest.approx(score-nominal_task["assessment"]["metrics"][k])
        assert report["change_from_original_reset"][k]==pytest.approx(score-original["result"]["assessment"]["metrics"][k])


@pytest.mark.parametrize("bad",["indicator_endpoint","reset","failed_hold"])
def test_reject_wrong_release_or_failed_gate(bad):
    doc,reset,plant=map(study.io.pinned,(study.YAW,study.relay.RESET,study.indicator.LOW))
    if bad=="indicator_endpoint":
        doc["release"]["q_rad"]=doc["result"]["run"]["trace"][-1]["q_rad"]
    elif bad=="reset":
        doc["reset"]["q_rad"][0]=0
    else:
        doc["phases"]["hold"]["released"]=False
    with pytest.raises(ValueError):
        study.release_from(doc,reset,plant)
