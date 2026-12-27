import json
import subprocess

import pytest

from scripts import profile_label_roll_review as profile


def test_profile_bounds_worker_and_propagates_report(monkeypatch):
    def run(args, **kwargs):
        assert args[-1] == "--worker"
        assert kwargs["timeout"] == profile.TIMEOUT_S
        assert kwargs["check"] and kwargs["capture_output"]
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"status": "ok"}))
    monkeypatch.setattr(profile.subprocess, "run", run)
    assert profile.profile() == {"status": "ok"}


def test_profile_does_not_hide_timeout(monkeypatch):
    def run(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])
    monkeypatch.setattr(profile.subprocess, "run", run)
    with pytest.raises(subprocess.TimeoutExpired):
        profile.profile()
