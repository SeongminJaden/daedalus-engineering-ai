import json
import subprocess
from types import SimpleNamespace

import pytest
from scripts import profile_web_high_detail_review as profile


def test_worker_result_is_bound_to_case(monkeypatch):
    def worker(*args, **kwargs):
        assert kwargs["timeout"] == 60
        assert kwargs["env"]["OPENBLAS_NUM_THREADS"] == "1"
        return SimpleNamespace(stdout=json.dumps({"case": "identity", "wall_seconds": 1}))
    monkeypatch.setattr(profile.subprocess, "run", worker)
    assert profile.run("identity")["status"] == "measured"
    with pytest.raises(ValueError, match="Mismatched"):
        profile.run("shifted")


def test_timeout_failure_and_invalid_inputs(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 60)
    monkeypatch.setattr(profile.subprocess, "run", timeout)
    assert profile.run("identity")["status"] == "timeout"
    def failed(*args, **kwargs):
        raise subprocess.CalledProcessError(3, "worker")
    monkeypatch.setattr(profile.subprocess, "run", failed)
    assert profile.run("shifted") == {"case": "shifted", "status": "failed", "exit_code": 3}
    for case, seconds in [("unknown", 60), ("identity", 0), ("identity", True)]:
        with pytest.raises(ValueError):
            profile.run(case, seconds)
