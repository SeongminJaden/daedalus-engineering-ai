import json

import pytest

from projects.manipulator import embodiment_drive_family_folds as history
from projects.manipulator import embodiment_bayonet_cap_replay as study


def test_reproduce_without_policy_query(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Derating replay attempted policy inference")

    monkeypatch.setattr(study.parent.cube, "extend", forbidden)
    assert (json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()


def test_actual_clamp_and_baseline_controls():
    data = json.loads(study.ARCHIVE.read_bytes())
    base = history.source.radial.previous.pinned(study.parent.ARCHIVE, study.SHA)
    assert data["active_cap_nm"] == 3.5
    assert data["original_budget_choices"]["lower_torque"] is data["commissioning_under_changed_cap"] is None
    for part, case in data["cases"].items():
        controls = base["task"]["cases"][part]["modes"]["adapted"]["legs"]
        for row, baseline in zip(case["marks"], controls, strict=True):
            old = baseline["outcome"]["run"]
            assert row["baseline_trace_sha256"] == old["trace_sha256"]
            assert row["fixed_trace_margin_nm"] == 3.5 - old["peak_requested_nm"]
            if row["status"] == "blocked":
                assert row["run"] is row["command_m"] is row["start_state_sha256"] is None
                continue
            run = row["run"]
            assert run["plant_inertia_kg_m2"] == case["identity"]["inertia_kg_m2"]
            commands = [r["command"] for r in run["trace"] if r["command"]]
            for cmd in commands:
                assert cmd["applied_nm"] == [min(3.5, max(-3.5, value)) for value in cmd["requested_nm"]]
            if row["fixed_trace_margin_nm"] >= 0:
                assert run == old
            else:
                assert run["clipped_commands"] and run["trace_sha256"] != old["trace_sha256"]


def test_null_suffix_and_drive_specific_results():
    data = json.loads(study.ARCHIVE.read_bytes())
    cases = data["cases"]
    light = next(c for k,c in cases.items() if "ak80" in k)
    heavy = next(c for k,c in cases.items() if "ak10" in k)
    assert [r["status"] for r in light["marks"]] == ["failed", "blocked"]
    assert light["marks"][1]["fixed_trace_margin_nm"] > 0
    assert heavy["all_marks_pass"] and heavy["passed"] == heavy["required"] == 2
