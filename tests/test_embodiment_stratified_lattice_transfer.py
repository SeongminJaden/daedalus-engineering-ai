import copy
import json
import math
import os
from pathlib import Path
from unittest.mock import Mock

import pytest
from projects.manipulator import embodiment_stratified_lattice_transfer as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("STRATIFIED_LATTICE_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_paired_seal_and_geometry_rules(report):
    seal,starts,_,model,donor,prep=study.prepare()
    assert seal["sha256"]==report["registration"]["sha256"] and len(starts)==2
    old=study.io.pinned(study.CONTROL)["registration"]["body"]["selected_goal_m"]
    for h in study.HEIGHTS:
        screen=seal["body"]["screens"][str(h)]
        cells=screen["cells"]
        assert len(cells)==25 and all(c["xyz_mm"][2]==h for c in cells)
        selected=min((c["worst_travel_m"],c["xyz_mm"]) for c in cells if c["eligible"])[1]
        assert selected==screen["recommended_xyz_mm"]
        assert math.dist([x/1000 for x in selected],old)>=.02
    altered=copy.deepcopy(seal)
    altered["body"]["screens"]["95"]["recommended_xyz_mm"]=None
    guard=Mock(side_effect=AssertionError("tampered registration reached inference"))
    with pytest.raises(ValueError):
        study.evaluate(altered,starts,guard,model,donor,prep)
    guard.assert_not_called()


def test_trace_lineage_and_null_censoring(report):
    total=0
    for h in study.HEIGHTS:
        c=report["cases"][str(h)]
        goal=c["registration"]["body"]["selected_goal_m"]
        assert c["registration"]["body"]["paired_registration_sha256"]==report["registration"]["sha256"]
        assert len(c["rows"])==c["design_count"]==2
        for row,ref in zip(c["rows"],(study.lattice.grid.lower.YAW,study.lattice.grid.YAW),strict=True):
            ctrl=study.io.pinned(ref)
            state=study.relay.cap.verify_release(ctrl)
            assert row["start"]==dict(identity=ctrl["identity"],release_sha256=study.io.digest(state))
            keys=set()
            for p in row["policies"].values():
                if p["action"]["command_m"] is None:
                    assert p["execution"] is None and p["physical_passed"] is None
                else:
                    keys.add(p["execution"])
                    w=row["executions"][p["execution"]]
                    assert w["assessment"]["goal_m"]==goal and w["assessment"]["passed"]==p["physical_passed"]
            assert keys==set(row["executions"])
            for w in row["executions"].values():
                run=w["run"]
                if run is not None:
                    total+=1
                    assert run["ticks"]==64 and all(run["trace"][0][k]==v for k,v in state.items())
                    assert study.io.digest(run["trace"])==w["assessment"]["trace_sha256"]
    assert total==report["unique_plant_runs"]<=4
