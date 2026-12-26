import hashlib
import json

import pytest

from scripts.bind_app_workcell_plan import ROOT, PINS, bind


def test_binding_checks_actual_bytes_and_receipts():
    settings = b'{"preset":"fixture-control"}'
    name = next(iter(PINS))
    result = bind([], settings, "declared-build")
    assert result["plan"]["next_case"] == name
    assert result["next_source_sha256"] == PINS[name]
    row = dict(file=name, source_sha256=PINS[name], run_id="control-1",
               settings_sha256=hashlib.sha256(settings).hexdigest(), build="declared-build",
               status="completed", output_sha256="a"*64, output_verified=True,
               measurement_complete=True)
    assert bind([row], settings, "declared-build")["plan"]["next_case"] == list(PINS)[1]
    with pytest.raises(ValueError, match="settings"):
        bind([row], b'{"preset":"changed"}', "declared-build")
    with pytest.raises(ValueError):
        bind([row, row], settings, "declared-build")
    assert result["spending_authorized"] is False


def test_changed_local_mesh_is_rejected(tmp_path):
    for name in PINS:
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    name = list(PINS)[1]
    (tmp_path / name).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Local source"):
        bind([], b'{"preset":"control"}', "declared-build", tmp_path)


def test_empty_settings_rejected():
    with pytest.raises(ValueError, match="settings"):
        bind([], json.dumps({}).encode(), "declared-build")
