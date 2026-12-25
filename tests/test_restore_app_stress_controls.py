import pytest

from scripts.restore_app_stress_controls import digest, save_verified


def test_verified_write_preserves_existing_files(tmp_path):
    path = tmp_path / "source.glb"
    blob = b"synthetic"
    assert save_verified(path, blob, digest(blob)) == "created"
    assert save_verified(path, blob, digest(blob)) == "already_verified"
    path.write_bytes(b"user edit")
    with pytest.raises(ValueError, match="Existing"):
        save_verified(path, blob, digest(blob))
    assert path.read_bytes() == b"user edit"


def test_bad_generation_does_not_write(tmp_path):
    path = tmp_path / "source.glb"
    with pytest.raises(ValueError, match="Generated"):
        save_verified(path, b"wrong", digest(b"expected"))
    assert not path.exists()
