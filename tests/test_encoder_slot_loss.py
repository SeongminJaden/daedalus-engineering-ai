import hashlib
import json

import numpy as np
import pytest

from scripts import encoder_slot_loss as loss
from scripts.check_encoder_disk import decode


def test_blocked_geometry_against_point_decoder():
    result = loss.control()
    assert result == json.loads((loss.phase.ROOT / "encoder-slot-loss-control-v1.json").read_text())
    assert result["absent_slots"] == [0]
    assert decode(loss.disk(block_first=True))["signed_counts"] == 2044
    for row in result["rows"]:
        assert row["count_range"] == [2044, 2044]
        assert not row["suppressed_slots"]


def test_relocated_loss_has_same_count():
    mesh = loss.disk(block_first=True)
    mesh.apply_transform(loss.trimesh.transformations.rotation_matrix(
        -17 * np.pi * 2 / loss.phase.SLOTS, [0, 1, 0]))
    data = mesh.export(file_type="glb")
    result = loss.inspect(data, hashlib.sha256(data).hexdigest())
    assert result["absent_slots"] == [17]
    assert result["rows"] == loss.control()["rows"]


def test_intact_source_and_ambiguous_correspondence():
    data = (loss.phase.ROOT / "encoder-disk-001.glb").read_bytes()
    assert not loss.inspect(data, loss.pair.SOURCE)["absent_slots"]
    with pytest.raises(ValueError):
        loss.inspect(data, "0"*64)
    for arcs in ([[0, .1], [.2, .3]], [[.4, 1.1]], [[-.25, .25]]):
        with pytest.raises(ValueError):
            loss.assign(np.array(arcs))


def test_exposure_loss_preserves_original_slot_id(monkeypatch):
    # Slot zero absent, slot 17 present but too narrow for the beam.
    arcs = np.arange(1, 512)[:, None] + np.array([0., .5])
    arcs[16] = [17.24, 17.26]
    monkeypatch.setattr(loss.phase, "openings", lambda mesh: arcs)
    data = (loss.phase.ROOT / "encoder-disk-001.glb").read_bytes()
    result = loss.inspect(data, loss.pair.SOURCE)
    assert result["absent_slots"] == [0]
    assert all(row["suppressed_slots"] == [17] for row in result["rows"])


@pytest.mark.parametrize("offset", [17, -1])
def test_registered_loss_in_rotated_glb(offset):
    mesh = loss.disk(block_first=True)
    mesh.apply_transform(loss.trimesh.transformations.rotation_matrix(
        -offset * np.pi * 2 / loss.phase.SLOTS, [0, 1, 0]))
    data = mesh.export(file_type="glb")
    result = loss.inspect(data, hashlib.sha256(data).hexdigest(), home=True)
    assert result["absent_slots"] == [offset % 512]
    assert result["home"]["offset_slots"] == offset % 512
    assert result["absent_from_home"] == [0]


def test_home_guard_and_archive():
    assert loss.control(home=True) == json.loads(
        (loss.phase.ROOT / "encoder-slot-home-control-v2.json").read_text())
    track = np.zeros(512 * 32, dtype=bool)
    for indices in ([], [0, 1], list(range(16)) + [36], list(range(4, 20)), list(range(25))):
        track[:] = False
        track[indices] = True
        with pytest.raises(ValueError):
            loss.home_index(track)
    track[:] = False
    track[-1:] = track[:15] = True
    assert loss.home_index(track)["offset_slots"] == 0
