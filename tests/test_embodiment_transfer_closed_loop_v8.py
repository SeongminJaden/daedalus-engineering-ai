import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v8 as v8


def test_missing_deltas_and_duplicate_station():
    rows={}
    for assignment in ("matched","torque_only"):
        for origin in ("zero","half"):
            rows[f"{assignment}_{origin}_wall_comparison"] = [
                dict(task_id=f"inspection_riser-{n:02d}",nominal_minus_lower=dict(
                    transfer_rms_m=None,peak_displacement_m=0.,effective_margin_nm_rad=10.)) for n in (1,2)]
    summary=v8.summarize(rows)["wall_delta_summary"]["nominal_minus_lower"]
    assert summary["transfer_rms_m"]["observed_pairs"]==0
    assert summary["transfer_rms_m"]["minimum"]==dict(value=None,witnesses=[])
    assert len(summary["effective_margin_nm_rad"]["maximum"]["witnesses"])==8
    assert summary["peak_displacement_m"]["unchanged"]==8
    rows["matched_half_wall_comparison"][-1]["task_id"]="inspection_riser-01"
    with pytest.raises(ValueError,match="distinct"):
        v8.summarize(rows)


def test_eight_recomputed_comparisons_and_parent_preservation():
    m,p=ext.runner.cmds.qualification.assets()
    parent=ext.runner.fixture.load("embodiment-transfer-closed-loop-v7.json",v8.PARENT_SHA)
    d=json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v8.json").read_bytes())
    ext.validate(m,p,d,8)
    assert d["executed_cases"]==16 and d["added_cases"]==2 and d["parent_sha256"]==v8.PARENT_SHA
    assert d["cases"][:14]==parent["cases"] and d["development_parity"]==parent["development_parity"]
    assert all(d[k]==v for k,v in parent.items() if k.endswith("_wall_comparison"))
    assert all((row["status"]=="unexecuted")==(row["physical_wall_mm"]==5.98) for row in d["roster"])
    assert d==v8.summarize(d)
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for lower,new in zip(d["cases"][:8],d["cases"][8:],strict=True):
        assert lower["task_sha256"]==new["task_sha256"]
        condition=new["condition"]
        assert condition["velocity_phase"]==lower["condition"]["velocity_phase"]
        assert condition["assignment"]==lower["condition"]["assignment"]
        origin="half" if condition["velocity_phase"] else "zero"
        comp,=(r for r in d[f"{condition['assignment']}_{origin}_wall_comparison"] if r["task_id"]==new["task_id"])
        t=new["trial"]
        if t["rigid"]["completed"] and lower["trial"]["rigid"]["completed"]:
            assert comp["nominal_minus_lower"]["transfer_rms_m"]==t["rigid"]["transfer_rms_m"]-lower["trial"]["rigid"]["transfer_rms_m"]
        if condition == p["evaluation_cells_per_target"][7]:
            reasons=ext.runner.evidence.cell(-20,t,control)["failure_reasons"]
            if not t["run"]["fit"] or t["run"]["fit"]["mass_kg"] is None:
                reasons.append("unassessed_payload_estimate")
            assert new["failure_reasons"]==reasons and new["status"]==("fail" if reasons else "pass")
