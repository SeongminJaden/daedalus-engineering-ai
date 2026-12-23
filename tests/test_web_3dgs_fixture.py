import hashlib
import math
import struct

from scripts import prepare_web_3dgs_fixture as fixture


def test_binary_ply_layout_count_and_manifest_are_deterministic():
    payload = fixture.encode()
    header, body = payload.split(b"end_header\n", 1)
    assert b"format binary_little_endian 1.0" in header
    assert b"element vertex 378" in header
    assert hashlib.sha256(payload).hexdigest() == "47e62d445cd3d66ff561e4da4836fbd7a1d3fa915198b37324b138c737d8c199"
    assert len(body) == 378 * len(fixture.PROPERTIES) * 4
    record = fixture.manifest(payload)
    assert record["groups"] == {"plate": 240, "rail": 40, "guard": 98}
    assert record["bounds_m"] == {"x": [-.19, .19], "y": [-.13, .13], "z": [0.0, .157]}
    assert record["sha256"] == hashlib.sha256(payload).hexdigest()


def test_gaussian_rows_are_finite_positive_scale_and_unit_quaternion():
    data = fixture.encode()
    header, body = data.split(b"end_header\n", 1)
    names = [line.split()[-1].decode() for line in header.splitlines() if line.startswith(b"property float ")]
    width = len(names)
    assert names == fixture.PROPERTIES
    for i in range(378):
        row = struct.unpack_from("<" + "f" * width, body, i * width * 4)
        assert all(math.isfinite(value) for value in row)
        assert math.isclose(math.sqrt(sum(q * q for q in row[-4:])), 1.0, abs_tol=1e-7)
        assert all(math.exp(value) > 0 for value in row[-7:-4])
