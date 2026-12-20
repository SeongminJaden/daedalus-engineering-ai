import json

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v5 as v5


def test_missing_metrics_are_not_passes_or_zero_change():
    assert all(x is None for x in v5.measurements({"status":"excluded"}).values())
    partial = dict(trial=dict(sample_count=767,rigid=dict(completed=False,transfer_rms_m=.001)))
    assert all(x is None for x in v5.measurements(partial).values())
    partial["trial"]["common_support_peaks"] = None
    assert all(x is None for x in v5.measurements(partial).values())


def test_nominal_pair_retains_lower_wall_and_replays_margins():
    m,p = ext.runner.cmds.qualification.assets()
    parent = ext.runner.fixture.load("embodiment-transfer-closed-loop-v4.json",v5.PARENT_SHA)
    data = json.loads((ext.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v5.json").read_bytes())
    assert data["parent_sha256"]==v5.PARENT_SHA
    assert data["cases"][:8]==parent["cases"] and data["development_parity"]==parent["development_parity"]
    assert data["executed_cases"]==10 and sum(r["status"]=="unexecuted" for r in data["roster"])==14
    ext.validate(m,p,data,5)
    assert data==v5.compare(data)
    control=ext.runner.fixture.load(ext.runner.evidence.CONTROL,p["source_sha256"][ext.runner.evidence.CONTROL])
    for old,new,compared in zip(parent["cases"][:2],data["cases"][-2:],data["matched_zero_wall_comparison"],strict=True):
        assert old["task_sha256"]==new["task_sha256"] and new["condition"]==p["evaluation_cells_per_target"][4]
        trial = new["trial"]
        reasons = ext.runner.evidence.cell(0,trial,control)["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert new["failure_reasons"] == reasons
        assert new["status"] == ("fail" if reasons else "pass")
        if trial["rigid"]["completed"]:
            assert compared["nominal_minus_lower"]["transfer_rms_m"] == (
                trial["rigid"]["transfer_rms_m"] - old["trial"]["rigid"]["transfer_rms_m"])
