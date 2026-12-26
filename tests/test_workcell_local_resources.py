import json
import subprocess
import statistics
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import measure_workcell_local_resources as resources


def test_bounds_and_unknown_source():
    for repeats, timeout in ((0, 60), (6, 60), (1, 0), (1, 121), (True, 60)):
        with pytest.raises(ValueError):
            resources.measure(repeats, timeout)
    with pytest.raises(ValueError, match="Unknown"):
        resources.worker("unregistered.glb")


def test_worker_failure_does_not_become_a_measurement(monkeypatch):
    def run(args, **kwargs):
        name = args[-1]
        if name == next(iter(resources.PINS)):
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        return SimpleNamespace(stdout=json.dumps(dict(file=name, sha256=resources.PINS[name],
            elapsed_seconds=2., peak_process_rss_bytes=123)))
    monkeypatch.setattr(resources.subprocess, "run", run)
    result = resources.measure(2, 1)
    first, second = result["cases"]
    assert first["status"] == "unresolved" and first["median_seconds"] is None
    assert second["status"] == "measured" and second["median_seconds"] == 2.
    assert second["max_peak_rss_bytes"] == 123


def test_mismatched_worker_identity_is_rejected(monkeypatch):
    monkeypatch.setattr(resources.subprocess, "run",
                        lambda *args, **kwargs: SimpleNamespace(stdout='{"file":"wrong","sha256":"wrong"}'))
    result = resources.measure(1, 1)
    assert all(row["status"] == "unresolved" for row in result["cases"])


def test_archived_samples_have_consistent_workload_and_summary():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-local-resources-v1.json"
    report = json.loads(path.read_text())
    assert [row["file"] for row in report["cases"]] == list(resources.PINS)
    for row, triangles in zip(report["cases"], (167370, 499146), strict=True):
        assert row["status"] == "measured" and len(row["samples"]) == 3
        assert all(s["sha256"] == resources.PINS[row["file"]] and s["triangles"] == triangles
                   and s["geometry_nodes"] == 147 and s["elapsed_seconds"] > 0
                   for s in row["samples"])
        assert row["median_seconds"] == statistics.median(s["elapsed_seconds"] for s in row["samples"])
        assert row["max_peak_rss_bytes"] == max(s["peak_process_rss_bytes"] for s in row["samples"])
