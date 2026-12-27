import json
from pathlib import Path

import pytest
from scripts import plan_app_bushing_isolation as study


@pytest.fixture(scope="module")
def result():
    return study.plan()


def test_authored_inputs_match_archive_and_do_not_authorize(result):
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-bushing-isolation-plan-v1.json"
    assert result == json.loads(archive.read_bytes())
    full, small = [row["input"] for row in result["cases"]]
    assert full["sha256"] != small["sha256"]
    assert (full["triangle_instances"], small["triangle_instances"]) == (392202, 3376)
    assert full["within_conservative_limits"] and small["within_conservative_limits"]
    assert all("app_history_unverified" in row["blockers"] for row in result["cases"])
    assert not result["execution_verified"] and not result["spending_authorized"]


def test_declared_history_blocks_duplicate_and_wrong_track(monkeypatch, result):
    name, blobs = study.inputs()
    monkeypatch.setattr(study, "inputs", lambda: (name, blobs))
    sha = result["cases"][0]["input"]["sha256"]
    receipt = dict(track="APP", source_sha256=sha, run_id="synthetic", status="completed")
    plan = study.plan([receipt])
    assert plan["cases"][0]["blockers"] == ["previous_app_input"]
    assert plan["cases"][1]["blockers"] == []
    for invalid in ([dict(receipt, track="WEB")], [receipt, receipt], [None]):
        with pytest.raises(ValueError):
            study.plan(invalid)
