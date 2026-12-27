import json

import pytest

from scripts import verify_label_roll_candidate_packet as verifier


@pytest.fixture(scope="module")
def candidate():
    return verifier.source.build(), verifier.source.manifest()


def write_packet(path, blob, manifest):
    (path / "label-roll-texture-motion.glb").write_bytes(blob)
    (path / "manifest.json").write_text(json.dumps(manifest))


def test_registered_packet(tmp_path, candidate):
    write_packet(tmp_path, *candidate)
    result = verifier.verify(tmp_path)
    assert result["source_sha256"] == verifier.source.SOURCE_SHA
    assert result["hypothetical_app_payload_bytes"] == 3969796
    assert not result["submission_authorized"]
    assert not result["runtime_vram_measured"]


def test_reject_changed_glb(tmp_path, candidate):
    blob, manifest = candidate
    write_packet(tmp_path, blob[:-1] + bytes([blob[-1] ^ 1]), manifest)
    with pytest.raises(ValueError, match="GLB"):
        verifier.verify(tmp_path)


def test_reject_claimed_live_approval(tmp_path, candidate):
    blob, manifest = candidate
    write_packet(tmp_path, blob, {**manifest, "billing_verified": True})
    with pytest.raises(ValueError, match="manifest"):
        verifier.verify(tmp_path)
