from pathlib import Path

import numpy as np
import trimesh

from scripts.check_encoder_disk import decode, disk, transmission


def test_source_matches_analytic_apertures():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/encoder-disk-001.glb"
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    samples = np.arange(16384)
    assert mesh.is_volume and mesh.euler_number == -1026
    np.testing.assert_array_equal(transmission(mesh, 27.5), samples % 32 < 16)
    np.testing.assert_array_equal(transmission(mesh, 22), samples < 16)
    assert decode(mesh) == dict(triangles=100356, samples=16384, a_pulses=512,
                                home_pulses=1, forward=2048, reverse=0,
                                invalid=0, signed_counts=2048)


def test_one_closed_slot_loses_four_counts_without_invalid_transition():
    result = decode(disk(block_first=True))
    assert result["signed_counts"] == 2044
    assert result["a_pulses"] == 511 and result["home_pulses"] == 1
    assert result["reverse"] == result["invalid"] == 0


def test_finer_sampling_preserves_quarter_period_offset():
    result = decode(disk(), 128)
    assert result["samples"] == 65536
    assert result["signed_counts"] == 2048 and result["invalid"] == 0
