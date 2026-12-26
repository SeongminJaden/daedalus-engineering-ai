import numpy as np
import pytest

from scripts.pack_workcell_positions import pack_values, unpack_values, pack, restore
from scripts.compare_complex_camera_pair import source_bytes


@pytest.mark.parametrize("bits", [12, 14])
def test_bit_roundtrip(bits):
    values = np.array([0, 1, 7, 1023, 2**bits-1], dtype=np.uint16)
    packed = pack_values(values, bits)
    assert len(packed) == (len(values)*bits+7)//8
    np.testing.assert_array_equal(unpack_values(packed, len(values), bits), values)


def test_source_bound_sidecar():
    raw = source_bytes("complex-workcell-002.glb")
    sidecar = pack(raw, 14)
    assert restore(raw, sidecar).startswith(b"glTF")
    with pytest.raises(ValueError):
        restore(raw, sidecar[:-1])
    with pytest.raises(ValueError):
        restore(raw, sidecar + b"x")
    with pytest.raises(ValueError):
        restore(raw, sidecar[:-1] + bytes([sidecar[-1] ^ 1]))
    with pytest.raises(ValueError):
        restore(raw[:-1] + bytes([raw[-1] ^ 1]), sidecar)
