import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v9 as v9


def test_upper_wall_requires_distinct_registered_pair():
    old=ext.runner.fixture.load("embodiment-transfer-closed-loop-v8.json",v9.PARENT_SHA)
    with pytest.raises(ValueError,match="wall"):
        v9.compare(old,upper=True)


def test_v9_preserves_summary_and_replays_upper_minus_nominal():
    manifest,p=ext.runner.cmds.qualification.assets()
    old=ext.runner.fixture.load("embodiment-transfer-closed-loop-v8.json",v9.PARENT_SHA)
    data=json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v9.json").read_bytes())
    ext.validate(manifest,p,data,9)
    assert data["cases"][:16]==old["cases"] and data["parent_sha256"]==v9.PARENT_SHA
    assert data["development_parity"]==old["development_parity"]
    assert data["wall_delta_summary"]==old["wall_delta_summary"]
    assert all(data[k]==v for k,v in old.items() if k.endswith("_wall_comparison"))
    assert data["executed_cases"]==18 and sum(r["status"]=="unexecuted" for r in data["roster"])==6
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for nominal,upper,row in zip(old["cases"][8:10],data["cases"][-2:],data["upper_matched_zero_wall_comparison"],strict=True):
        assert nominal["task_sha256"]==upper["task_sha256"] and upper["condition"]==p["evaluation_cells_per_target"][8]
        trial=upper["trial"]
        reasons=ext.runner.evidence.cell(0,trial,control)["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert upper["failure_reasons"]==reasons and upper["status"]==("fail" if reasons else "pass")
        if trial["rigid"]["completed"] and nominal["trial"]["rigid"]["completed"]:
            assert row["upper_minus_nominal"]["transfer_rms_m"]==(
                trial["rigid"]["transfer_rms_m"]-nominal["trial"]["rigid"]["transfer_rms_m"])
        assert row["upper_status"]==upper["status"] and row["nominal_status"]==nominal["status"]
