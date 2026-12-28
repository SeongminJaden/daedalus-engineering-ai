import struct

import pytest

from scripts.check_web_409_bytes import check


def test_wrong_version_and_unrelated_glb(tmp_path):
    path = tmp_path/"mirrored.glb"
    for version, reason in [(1, "version"), (2, "Different artifact")]:
        path.write_bytes(struct.pack("<4sII", b"glTF", version, 12))
        with pytest.raises(ValueError, match=reason):
            check(tmp_path)
