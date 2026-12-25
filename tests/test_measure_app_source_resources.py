import json
import subprocess
from types import SimpleNamespace

import pytest

from scripts import measure_app_source_resources as study


def test_isolated_workers_and_timeout(monkeypatch):
    calls = []
    def run(args, **kwargs):
        calls.append((args, kwargs))
        if len(calls) == 2:
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        return SimpleNamespace(stdout=json.dumps(dict(file=args[-1], peak_process_rss_bytes=123)))
    monkeypatch.setattr(study.subprocess, "run", run)
    report = study.measure(5)
    assert len(calls) == len(study.CASES)
    assert all(args[2] == "scripts.measure_app_source_resources" for args, _ in calls)
    assert report["cases"][1]["status"] == "timeout"
    assert all(kwargs["timeout"] == 5 and kwargs["check"] for _, kwargs in calls)


def test_invalid_limits_and_source_rejected():
    with pytest.raises(ValueError):
        study.measure(0)
    with pytest.raises(ValueError):
        study.worker("unknown")


def test_real_worker_entrypoint():
    import sys
    result = subprocess.run([sys.executable, "-m", "scripts.measure_app_source_resources",
                             "--worker", study.CASES[0]], capture_output=True,
                            text=True, check=True, timeout=30)
    row = json.loads(result.stdout)
    assert row["file"] == study.CASES[0]
    assert row["peak_process_rss_bytes"] > 0
    assert row["triangles"] == 32768
