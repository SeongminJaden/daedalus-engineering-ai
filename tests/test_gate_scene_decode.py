import pytest

from scripts import benchmark_gate_scene_decode as bench


def test_invalid_budget_and_hash(tmp_path):
    with pytest.raises(ValueError, match="repeat"):
        bench.measure(repeats=0)
    path = tmp_path / "wrong.glb"
    path.write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Changed"):
        bench.worker(path, "0" * 64)


def test_serial_pinned_decode_and_payload():
    report = bench.measure(repeats=1, timeout=30)
    parent, gate = (report["cases"][name] for name in ("parent", "gate"))
    assert parent["status"] == gate["status"] == "measured"
    a, b = parent["samples"][0], gate["samples"][0]
    assert b["nodes"] - a["nodes"] == 4 and b["triangles"] - a["triangles"] == 48
    assert b["elapsed_seconds"] > 0 and b["peak_process_rss_bytes"] > 0
    assert gate["payload_estimate"]["hypothetical_payload_bytes"] > parent["payload_estimate"]["hypothetical_payload_bytes"]
