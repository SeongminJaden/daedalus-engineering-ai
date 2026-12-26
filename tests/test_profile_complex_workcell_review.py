import json
from types import SimpleNamespace

import pytest

from scripts import profile_complex_workcell_review as study


def test_serial_profile_uses_bounded_workers(monkeypatch):
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(stdout=json.dumps(dict(source=command[-2], bits=command[-1])))

    monkeypatch.setattr(study.subprocess, "run", run)
    result = study.profile()
    assert [(r["source"], r["bits"]) for r in result["runs"]] == [
        (name, str(bits)) for name in study.PINS for bits in (0, 12)]
    assert all(k["timeout"] == 90 and k["check"] and k["capture_output"] for _, k in calls)


def test_reject_unregistered_control():
    with pytest.raises(ValueError, match="registered"):
        study.worker("unknown.glb", 12)
    with pytest.raises(ValueError, match="registered"):
        study.worker(next(iter(study.PINS)), 8)
