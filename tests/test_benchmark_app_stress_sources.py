import json

import pytest

from scripts.benchmark_app_stress_sources import CASES, benchmark
from scripts.audit_app_stress_texture import ROOT, DIRECTORY


def test_source_factorial_preserves_independent_geometry_and_texture_controls():
    if not all((DIRECTORY / name).is_file() for name in CASES):
        pytest.skip("Locally generated APP stress sources are unavailable")
    report = benchmark()
    saved = json.loads((ROOT / "docs/physical_ai/app-stress-source-benchmark-v1.json").read_text())
    rows = {r["file"]: r for r in report["cases"]}
    assert tuple(rows) == CASES
    for row in saved["cases"]:
        actual = rows[row["file"]]
        assert actual["sha256"] == row["sha256"]
        assert actual["hypothetical_payload_bytes"] == row["hypothetical_payload_bytes"]
        assert actual["geometry"]["rms_mm"] == pytest.approx(row["geometry"]["rms_mm"], abs=1e-12)
        assert actual["geometry"]["measured"] == 289
    low, mesh, texture, both = [rows[name] for name in CASES]
    assert low["geometry"] == texture["geometry"]
    assert mesh["geometry"] == both["geometry"]
    assert mesh["geometry"]["rms_mm"] < low["geometry"]["rms_mm"]
    assert texture["texture_dimensions"] == both["texture_dimensions"] == [4096, 4096]
    assert texture["hypothetical_payload_bytes"] > low["hypothetical_payload_bytes"]

    control = report["downsample_control"]
    assert control["source_sha256"] == texture["sha256"]
    assert control["mean_signed_edge_mae"] > 0
    assert control["reduced_edge_strength"] < control["source_edge_strength"]
    assert control["mean_rgb_mae"] == pytest.approx(saved["downsample_control"]["mean_rgb_mae"])
