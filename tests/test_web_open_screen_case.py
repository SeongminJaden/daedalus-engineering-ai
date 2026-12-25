import pytest

from scripts.prepare_web_open_screen_case import build, proposal
from scripts.compare_web_screen_surface import compare
from scripts.prepare_web_occlusion_workcell import prepare


def test_authored_open_screen_and_archive_check():
    blob = build()
    p = proposal()
    assert not p["exact_matches"] and not p["archived_scene_check"]["matching_jobs"]
    assert not p["submission_authorized"]
    assert compare(blob, source=blob)["status"] == "within_screen"
    assert compare(prepare()[0], source=blob)["status"] == "review"


def test_return_packet_rejects_mismatched_measurements(monkeypatch):
    import scripts.compare_web_open_screen_case as study
    monkeypatch.setattr(study, "visibility", lambda *a, **kw: dict(source_sha256="wrong", supplied_sha256="wrong"))
    with pytest.raises(ValueError):
        study.compare(build())


def test_archived_control_matches_proposal():
    import json
    from pathlib import Path
    root = Path("docs/physical_ai")
    proposal_record = json.loads((root / "web-open-screen-proposal-v1.json").read_bytes())
    control = json.loads((root / "web-open-screen-return-control-v1.json").read_bytes())
    assert proposal_record["source_sha256"] == proposal()["source_sha256"]
    assert control["identity"]["source_sha256"] == proposal_record["source_sha256"]
    assert control["identity"]["surface"]["status"] == "within_screen"
    assert control["closed_screen"]["surface"]["status"] == "review"
    assert control["closed_screen"]["visibility"]["rows"][0]["transitions"] == {"visible_to_occluded": 25}
