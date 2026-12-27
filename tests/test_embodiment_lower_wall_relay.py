import copy
import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_lower_wall_relay as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("LOWER_WALL_RELAY_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_fixed_target_own_release_and_gates(report):
    low,nominal,prior=map(study.io.pinned,(study.LOW,study.coverage.four.CONTROL,study.CONTROL))
    r=report["result"]
    old=nominal["rows"]["3.60"]
    p=report["registration"]["body"]
    assert p["selected_goal_m"]==nominal["goal_m"] and len(p["candidates"])==1
    for k in ("model_sha256","history_sha256","training_exclusion_sha256","ticks","rates_hz","caps","limits","payload_kg"):
        assert p[k]==old["registration"]["body"][k]
    assert report["commission"]==prior["lower_sample"]["commission"]
    assert r["start"]["identity"]==low["identity"] and r["start"]!=old["result"]["start"]
    study.validate(r,report["registration"],prior["lower_sample"],low["release"])
    assert r["assessment"]["passed"] and all(r["run"]["checks"].values()) and r["run"]["clipped_commands"]==0
    metrics=r["assessment"]["metrics"]
    assert metrics["requested_nm"]==r["run"]["peak_requested_nm"] and metrics["stress_pa"]==r["run"]["stress_pa"]
    assert metrics["tracking_m"]==r["run"]["trace"][-1]["error_m"]
    for k,v in report["change_from_nominal"].items():
        assert v==pytest.approx(metrics[k]-old["result"]["assessment"]["metrics"][k])
    assert report["unobserved_lower_cells"]==["yaw_indicator","yaw_relay"]


def test_substituted_release_and_fabricated_metrics_refused(report):
    prior,low=map(study.io.pinned,(study.CONTROL,study.LOW))
    altered=copy.deepcopy(low["release"])
    altered["q_rad"][0]+=1e-6
    with pytest.raises(ValueError,match="release"):
        study.validate(report["result"],report["registration"],prior["lower_sample"],altered)
    missing=dict(report["result"],run=None)
    with pytest.raises(ValueError,match="unobserved"):
        study.validate(missing,report["registration"],prior["lower_sample"],low["release"])
    study.validate(dict(missing,assessment=dict(metrics=None,trace_sha256=None)),report["registration"],prior["lower_sample"],low["release"])
