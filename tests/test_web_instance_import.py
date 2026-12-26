import json
import pytest
from pathlib import Path

from scripts import audit_web_instance_import as study
from scripts import screen_web_uv_weld as weld


def test_import_report_and_geometry():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/web-instance-import-v1.json").read_text())
    assert report["source_target_meshes"] == 12
    assert report["candidate_target_meshes"] == 1
    assert max(r["max_world_vertex_error_m"] for r in report["rows"]) < 2e-7
    assert max(r["max_uv_error"] for r in report["rows"]) < 2e-6


def test_import_detects_position_only_weld():
    source, _ = study.bank.bank.choose.export.candidate()
    base = study.compact.compact(study.bank.build(study.bank.bank.build(source, 12)))
    unsafe, _ = weld.weld(base, "position")
    # A weld changes vertex topology, so a strict importer must reject it.
    with pytest.raises(ValueError, match="topology"):
        study.compare(base, unsafe)
