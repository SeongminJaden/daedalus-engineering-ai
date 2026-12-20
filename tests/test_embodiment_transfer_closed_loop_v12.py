import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v12 as v12


def test_incomplete_checkpoint_cannot_validate_as_final():
    m,p=ext.runner.cmds.qualification.assets()
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v11.json",v12.PARENT_SHA)
    with pytest.raises(ValueError, match="Missing"):
        ext.validate(m,p,parent,12)
    with pytest.raises(ValueError,match="index"):
        ext.validate(m,p,parent,13)


def test_complete_roster_and_independent_eight_pair_summary():
    manifest,protocol=ext.runner.cmds.qualification.assets()
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v11.json",v12.PARENT_SHA)
    result=json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v12.json").read_bytes())
    ext.validate(manifest,protocol,result,12)
    assert result["cases"][:-2]==parent["cases"] and result["parent_sha256"]==v12.PARENT_SHA
    assert result["assigned_cases"]==result["executed_cases"]==len(result["roster"])==24
    assert not any(r["status"]=="unexecuted" for r in result["roster"])
    assert result["development_parity"]==parent["development_parity"]
    assert result["wall_delta_summary"]==parent["wall_delta_summary"]
    assert all(result[k]==v for k,v in parent.items() if k.endswith("_wall_comparison"))
    summary=result["upper_wall_delta_summary"]
    assert summary["pairs"]==8 and "upper_minus_nominal" in summary
    diffs=[]
    for nominal,upper in zip(result["cases"][8:16],result["cases"][16:],strict=True):
        assert nominal["task_sha256"]==upper["task_sha256"]
        left,right=nominal["condition"],upper["condition"]
        assert (left["assignment"],left["velocity_phase"])==(right["assignment"],right["velocity_phase"])
        assert (left["physical_wall_mm"],right["physical_wall_mm"])==(5.96,5.98)
        lo,hi=nominal["trial"],upper["trial"]
        diffs.append(dict(transfer_rms_m=hi["rigid"]["transfer_rms_m"]-lo["rigid"]["transfer_rms_m"],
                          peak_displacement_m=hi["common_support_peaks"]["displacement_m"]["displacement_m"]-
                                              lo["common_support_peaks"]["displacement_m"]["displacement_m"],
                          effective_margin_nm_rad=hi["support"]["effective_margin_nm_rad"]-lo["support"]["effective_margin_nm_rad"]))
    for metric,bounds in summary["upper_minus_nominal"].items():
        values=[r[metric] for r in diffs]
        assert bounds["observed_pairs"]==8 and bounds["increases"]==sum(x>0 for x in values)
        assert bounds["decreases"]==sum(x<0 for x in values)
        assert (bounds["minimum"]["value"],bounds["maximum"]["value"])==(min(values),max(values))
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,protocol["source_sha256"][ext.runner.evidence.CONTROL])
    for zero,half in zip(parent["cases"][-2:],result["cases"][-2:],strict=True):
        t=half["trial"]
        assert half["condition"]==protocol["evaluation_cells_per_target"][-1]
        if zero["trial"]["prefix_count"]==t["prefix_count"]==98:
            assert t["prefix_sha256"]==zero["trial"]["prefix_sha256"]
        reasons=ext.runner.evidence.cell(-20,t,control)["failure_reasons"]
        if not t["run"]["fit"] or t["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert half["failure_reasons"]==reasons and half["status"]==("fail" if reasons else "pass")
