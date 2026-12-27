import subprocess

import pytest

from scripts import profile_beta_local_checks as study


def test_real_local_worker_reports_bounded_measurements():
    result = study.run_check("app-stress", 30)
    assert result["status"] == "eligible"
    assert len(result["source_sha256"]) == 64 and result["source_bytes"] > 0
    assert result["wall_seconds"] > 0 and result["cpu_seconds"] > 0
    assert result["peak_rss_bytes"] > 0


def test_timeout_failure_and_invalid_worker_are_not_measurements(monkeypatch):
    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == 1
        raise subprocess.TimeoutExpired(args[0], 1)

    monkeypatch.setattr(study.subprocess, "run", timeout)
    assert study.run_check("web-target", 1)["status"] == "timeout"
    monkeypatch.setattr(study.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "failure"))
    assert study.run_check("web-target")["status"] == "failed"
    monkeypatch.setattr(study.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, "[]", ""))
    assert study.run_check("web-target")["status"] == "invalid_worker_output"
    with pytest.raises(ValueError):
        study.run_check("unknown")


def test_focused_profile_does_not_run_unrelated_controls(monkeypatch):
    seen = []
    monkeypatch.setattr(study, "run_check", lambda name: seen.append(name) or dict(check=name))
    result = study.profile(focus=True)
    assert seen == list(study.FOCUSED)
    assert result["schema"] == "daedalus.beta_focused_local_profile.v1"
