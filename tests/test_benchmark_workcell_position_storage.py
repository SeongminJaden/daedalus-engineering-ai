import pytest

from scripts.benchmark_workcell_position_storage import benchmark
from scripts import pack_workcell_positions as packed


@pytest.mark.parametrize("repeats", [0, 6, 1.5, True])
def test_bounded_repetitions(repeats):
    with pytest.raises(ValueError):
        benchmark(b"", repeats)


def test_measured_sizes_and_reconstruction_identity():
    result = benchmark(packed.source_bytes(packed.SOURCE), repeats=1)
    assert result["float32_position_bytes"] == 2654208
    assert result["lossless_zlib_position_bytes"] < result["float32_position_bytes"]
    assert [c["bits"] for c in result["cases"]] == [12, 14]
    assert result["cases"][1]["restored_sha256"] == (
        "a84023d185b47f32ee60dcf6f30b23c100b379afff1b48cc0e4390b8ff88ccd1")
    assert all(c["median_seconds"]["pack"] > 0 for c in result["cases"])
