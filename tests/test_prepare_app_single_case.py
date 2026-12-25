import pytest

from scripts.prepare_app_single_case import FILE, MANIFEST, verify, write


def test_single_control_and_tamper_detection(tmp_path):
    path = tmp_path / "smoke"
    result = write(path,"smoke",100_000_000)
    assert sorted(p.name for p in path.iterdir()) == [FILE,MANIFEST]
    assert not result["submission_authorized"] and not result["host_verified"]
    assert verify(path) == result
    with pytest.raises(FileExistsError):
        write(path,"smoke",100_000_000)
    (path / FILE).write_bytes(b"tampered")
    with pytest.raises(ValueError,match="pinned"):
        verify(path)


def test_unverified_prerequisite_and_small_budget_block_preparation(tmp_path):
    for case,limit in (("roller",100_000_000),("smoke",1)):
        path = tmp_path / case
        with pytest.raises(ValueError,match="eligible"):
            write(path,case,limit)
        assert not path.exists()


def test_stress_control_is_pinned_and_does_not_unlock_successors(tmp_path):
    path = tmp_path / "stress"
    result = write(path,"stress-base",100_000_000)
    assert result["source_file"] == "surface-128-512.glb"
    assert verify(path)["sha256"] == result["sha256"]
    with pytest.raises(ValueError,match="eligible"):
        write(tmp_path / "next","stress-mesh",100_000_000)
