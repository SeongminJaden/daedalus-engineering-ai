import json
import math
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_ejector_plate_transfer as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("EJECTOR_PLATE_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_fixed_grid_separation_and_sealed_parent_model(report):
    registration=report["registration"]
    p=registration["body"]
    assert registration["sha256"]==study.io.digest(p)
    assert [list(v) for v in p["marks_mm"]]==[[x,y,12] for y in (139,169,199) for x in (427,457,487)]
    adapter=study.io.pinned(study.ADAPTER)
    assert p["combined_model_sha256"]==adapter["model"]["sha256"]==study.io.digest(adapter["model"]["body"])
    assert p["model_sha256"]==adapter["model"]["body"]["parent_sha256"]
    selected=next(c for c in p["candidates"] if c["eligible"])
    assert selected["goal_m"]==p["selected_goal_m"]
    assert selected["spacing"]["historical_gap_m"]>=.02
    for c in adapter["protocol"]["cases"]:
        assert math.dist(c["goal_m"],p["selected_goal_m"])>=.02
    assert all(x["eligible"] and x["training_delta_gap_m"]>=.004 for x in selected["checks"])


def test_command_deduplication_actual_physics_and_censoring(report):
    total=0
    p=report["registration"]["body"]
    for row,ref in zip(report["rows"],(study.grid.lower.YAW,study.grid.YAW),strict=True):
        src=study.io.pinned(ref)
        state=study.relay.cap.verify_release(src)
        assert row["start"]==dict(identity=src["identity"],release_sha256=study.io.digest(state))
        unique=set()
        for entry in row["policies"].values():
            cmd=entry["action"]["command_m"]
            key=entry["execution"]
            if cmd is None:
                assert key is None and entry["physical_passed"] is None
                continue
            unique.add(key)
            assert key==study.io.digest(dict(arm=src["identity"],release=state,command_m=cmd,
                                            registration_sha256=report["registration"]["sha256"]))
            witness=row["executions"][key]
            assert witness["assessment"]["passed"]==entry["physical_passed"]
            if witness["run"] is not None:
                run=witness["run"]
                assert run["ticks"]==64 and p["payload_kg"]==.15
                assert all(run["trace"][0][k]==v for k,v in state.items())
                assert study.io.digest(run["trace"])==witness["assessment"]["trace_sha256"]
        assert set(row["executions"])==unique
        total+=sum(w["run"] is not None for w in row["executions"].values())
    assert report["unique_plant_runs"]==total<=2
