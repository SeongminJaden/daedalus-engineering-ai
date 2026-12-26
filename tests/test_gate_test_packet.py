import json

import pytest

from scripts import prepare_gate_test_packet as packet


def test_packet_is_pinned_and_never_overwrites(tmp_path):
    directory = tmp_path / "gate"
    report = packet.write_packet(directory)
    assert report["offline_candidate"] and not report["web_submission_authorized"]
    assert not report["app_submission_authorized"] and not report["live_job_list_verified"]
    assert not report["archived_exact_jobs"] and not report["archived_canonical"]["matching_jobs"]
    assert packet.gate.sha((directory / report["file"]).read_bytes()) == report["sha256"]
    assert json.loads((directory / "manifest.json").read_text()) == report
    with pytest.raises(FileExistsError):
        packet.write_packet(directory)


def test_changed_source_is_rejected():
    with pytest.raises(ValueError, match="pinned"):
        packet.manifest(packet.gate.source_blob() + b"x")


def test_failed_local_screen_does_not_create_packet(tmp_path, monkeypatch):
    directory = tmp_path / "blocked"
    monkeypatch.setattr(packet, "manifest", lambda _: dict(offline_candidate=False))
    with pytest.raises(ValueError, match="failed local screen"):
        packet.write_packet(directory)
    assert not directory.exists()
