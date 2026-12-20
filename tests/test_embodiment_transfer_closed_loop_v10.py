import json

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v10 as v10


def test_requests_only_registered_pair(monkeypatch):
    monkeypatch.setattr(v10, "extend", lambda version, sha: (version, sha))
    monkeypatch.setattr(v10, "compare", lambda report, **settings: (report, settings))
    assert v10.study() == ((10, v10.PARENT_SHA), dict(phase=.5, upper=True))


def test_frozen_half_bin_pair_and_archive_lineage():
    manifest, protocol = ext.runner.cmds.qualification.assets()
    parent = ext.runner.fixture.load("embodiment-transfer-closed-loop-v9.json", v10.PARENT_SHA)
    data = json.loads((ext.runner.fixture.ROOT / "embodiment-transfer-closed-loop-v10.json").read_bytes())
    ext.validate(manifest, protocol, data, 10)
    assert data["cases"][:18] == parent["cases"] and data["parent_sha256"] == v10.PARENT_SHA
    assert data["development_parity"] == parent["development_parity"]
    assert data["wall_delta_summary"] == parent["wall_delta_summary"]
    assert all(data[k] == v for k,v in parent.items() if k.endswith("_wall_comparison"))
    assert data["executed_cases"] == 20 and sum(r["status"] == "unexecuted" for r in data["roster"]) == 4
    control = ext.runner.fixture.load(ext.runner.evidence.CONTROL, protocol["source_sha256"][ext.runner.evidence.CONTROL])
    for nominal, zero, upper, row in zip(parent["cases"][10:12], parent["cases"][-2:], data["cases"][-2:],
                                         data["upper_matched_half_wall_comparison"], strict=True):
        assert nominal["task_sha256"] == zero["task_sha256"] == upper["task_sha256"]
        assert upper["condition"] == protocol["evaluation_cells_per_target"][9]
        trial = upper["trial"]
        if trial["prefix_count"] == zero["trial"]["prefix_count"] == 98:
            assert trial["prefix_sha256"] == zero["trial"]["prefix_sha256"]
        reasons = ext.runner.evidence.cell(0,trial,control)["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert upper["failure_reasons"] == reasons and upper["status"] == ("fail" if reasons else "pass")
        if trial["rigid"]["completed"] and nominal["trial"]["rigid"]["completed"]:
            assert row["upper_minus_nominal"]["transfer_rms_m"] == (
                trial["rigid"]["transfer_rms_m"] - nominal["trial"]["rigid"]["transfer_rms_m"])
        assert row["upper_status"] == upper["status"] and row["nominal_status"] == nominal["status"]
