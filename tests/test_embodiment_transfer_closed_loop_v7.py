from copy import deepcopy
import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v7 as v7


def test_equal_bias_pairing_rejects_mismatched_readings():
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v6.json",v7.PARENT_SHA)
    added=deepcopy(parent["cases"][4:6])
    for c in added:
        c["condition"].update(physical_wall_mm=5.96,torque_wall_mm=5.96)
    parent["cases"].extend(added)
    with pytest.raises(ValueError,match="dimensions"):
        v7.compare(parent,assignment="torque_only")


def test_v7_witnesses_and_controls():
    m,p=ext.runner.cmds.qualification.assets()
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v6.json",v7.PARENT_SHA)
    data=json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v7.json").read_bytes())
    ext.validate(m,p,data,7)
    assert data["executed_cases"]==14 and data["cases"][:12]==parent["cases"]
    assert data["development_parity"]==parent["development_parity"] and data["parent_sha256"]==v7.PARENT_SHA
    for key in ("matched_zero_wall_comparison","matched_half_wall_comparison"):
        assert data[key]==parent[key]
    assert sum(c["status"]=="unexecuted" for c in data["roster"])==10
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for lower,new,diff in zip(parent["cases"][4:6],data["cases"][-2:],data["torque_only_zero_wall_comparison"],strict=True):
        assert lower["task_sha256"]==new["task_sha256"] and new["condition"]==p["evaluation_cells_per_target"][6]
        assert lower["condition"]["predictor_and_estimator_wall_mm"]==5.92
        assert new["condition"]["predictor_and_estimator_wall_mm"]==5.94
        trial=new["trial"]
        if trial["rigid"]["completed"] and lower["trial"]["rigid"]["completed"]:
            assert diff["nominal_minus_lower"]["transfer_rms_m"]==(
                trial["rigid"]["transfer_rms_m"]-lower["trial"]["rigid"]["transfer_rms_m"])
        reasons=ext.runner.evidence.cell(-20,trial,control)["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert new["failure_reasons"]==reasons and new["status"]==("fail" if reasons else "pass")
