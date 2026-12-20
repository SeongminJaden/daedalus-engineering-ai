import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v11 as v11


def test_upper_comparison_rejects_matched_half_control():
    parent = ext.runner.fixture.load("embodiment-transfer-closed-loop-v10.json", v11.PARENT_SHA)
    with pytest.raises(ValueError, match="assignment and phase"):
        v11.compare(parent, assignment="torque_only", upper=True)


def test_v11_paired_delta_and_prior_outcomes():
    m, p = ext.runner.cmds.qualification.assets()
    parent = ext.runner.fixture.load("embodiment-transfer-closed-loop-v10.json", v11.PARENT_SHA)
    data = json.loads((ext.runner.fixture.ROOT / "embodiment-transfer-closed-loop-v11.json").read_bytes())
    ext.validate(m,p,data,11)
    assert data["cases"][:20] == parent["cases"] and data["parent_sha256"] == v11.PARENT_SHA
    assert data["development_parity"] == parent["development_parity"]
    assert data["wall_delta_summary"] == parent["wall_delta_summary"]
    assert all(data[k] == v for k,v in parent.items() if k.endswith("_wall_comparison"))
    assert data["executed_cases"] == 22 and sum(r["status"] == "unexecuted" for r in data["roster"]) == 2
    control = ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for nominal, upper, row in zip(parent["cases"][12:14],data["cases"][-2:],
                                   data["upper_torque_only_zero_wall_comparison"],strict=True):
        assert nominal["task_sha256"] == upper["task_sha256"]
        assert upper["condition"] == p["evaluation_cells_per_target"][10]
        for record, thickness in ((nominal,5.96),(upper,5.98)):
            c = record["condition"]
            assert c["physical_wall_mm"] == c["torque_wall_mm"] == thickness
            assert c["predictor_and_estimator_wall_mm"] == round(thickness-.02,2)
        t = upper["trial"]
        reasons = ext.runner.evidence.cell(-20,t,control)["failure_reasons"]
        if not t["run"]["fit"] or t["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert upper["failure_reasons"] == reasons and upper["status"] == ("fail" if reasons else "pass")
        assert row["nominal_status"] == nominal["status"] and row["upper_status"] == upper["status"]
        if t["rigid"]["completed"] and nominal["trial"]["rigid"]["completed"]:
            assert row["upper_minus_nominal"]["transfer_rms_m"] == (
                t["rigid"]["transfer_rms_m"] - nominal["trial"]["rigid"]["transfer_rms_m"])
