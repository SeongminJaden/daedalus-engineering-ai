import json
from pathlib import Path

from scripts import web_indexer_guard_clearance as guard
from scripts.web_indexer_fixture import fixture


def test_guard_envelope_control_and_archive():
    result = guard.controls()
    assert result["identity"]["status"] == "within_screen"
    assert result["shifted_guard"]["status"] == "outside_screen"
    final = result["shifted_guard"]["samples"][-1]
    assert final["source_gap_mm"] > 1
    assert final["supplied_gap_mm"] < 0
    assert abs(final["error_mm"] - 2) < 1e-6
    archive = Path("docs/physical_ai/web-indexer-guard-clearance-v1.json")
    assert json.loads(archive.read_bytes()) == dict(proposal=guard.proposal(), **result)


def test_missing_guard_unresolved():
    assert guard.compare(fixture())["status"] == "unresolved"
