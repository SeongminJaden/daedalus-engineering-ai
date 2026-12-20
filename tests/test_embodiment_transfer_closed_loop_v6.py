import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v6 as v6


def test_half_comparison_rejects_zero_only_archive():
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v5.json",v6.PARENT_SHA)
    with pytest.raises(ValueError,match="phase"):
        v6.compare(parent,phase=.5)


def test_half_archive_keeps_zero_comparisons_and_replays_outcomes():
    m,p=ext.runner.cmds.qualification.assets()
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v5.json",v6.PARENT_SHA)
    d=json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v6.json").read_bytes())
    assert d["parent_sha256"]==v6.PARENT_SHA and d["development_parity"]==parent["development_parity"]
    assert d["cases"][:10]==parent["cases"] and d["executed_cases"]==12 and d["added_cases"]==2
    assert d["matched_zero_wall_comparison"]==parent["matched_zero_wall_comparison"]
    assert sum(r["status"]=="unexecuted" for r in d["roster"])==12
    ext.validate(m,p,d,6)
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for lower,zero,half,delta in zip(parent["cases"][2:4],parent["cases"][-2:],d["cases"][-2:],
                                     d["matched_half_wall_comparison"],strict=True):
        assert lower["task_sha256"]==zero["task_sha256"]==half["task_sha256"]
        assert half["condition"]==p["evaluation_cells_per_target"][5]
        t=half["trial"]
        if t["prefix_count"]==zero["trial"]["prefix_count"]==98:
            assert t["prefix_sha256"]==zero["trial"]["prefix_sha256"]
        if t["rigid"]["completed"] and lower["trial"]["rigid"]["completed"]:
            assert delta["nominal_minus_lower"]["transfer_rms_m"]==(
                t["rigid"]["transfer_rms_m"]-lower["trial"]["rigid"]["transfer_rms_m"])
        reasons=ext.runner.evidence.cell(0,t,control)["failure_reasons"]
        if not t["run"]["fit"] or t["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert half["failure_reasons"]==reasons and half["status"]==("fail" if reasons else "pass")
