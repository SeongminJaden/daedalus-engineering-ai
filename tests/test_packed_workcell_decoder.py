import json
from pathlib import Path

import pytest

from scripts import check_packed_workcell_decoder as decoder


@pytest.fixture(scope="module")
def pair():
    source, _ = decoder.build()
    candidate, _ = decoder.pack(source)
    return source, candidate


def test_decoder_matches_recorded_world_geometry(pair):
    result = decoder.compare(*pair)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/packed-workcell-decoder-v1.json"
    recorded = json.loads(path.read_text())
    assert result["nodes"] == recorded["nodes"] == 147
    assert result["triangles"] == recorded["triangles"] == 499146
    assert result["targets"] == 36 and result["max_world_error_um"] < 1
    assert result["source_sha256"] == recorded["source_sha256"]
    assert result["candidate_sha256"] == recorded["candidate_sha256"]
    assert [r["node"] for r in result["rows"]] == [r["node"] for r in recorded["rows"]]


def test_independent_decoder_catches_world_transform_error(pair, monkeypatch):
    load = decoder.trimesh.load_scene
    calls = 0

    def shifted(*args, **kwargs):
        nonlocal calls
        scene = load(*args, **kwargs)
        calls += 1
        if calls == 2:
            scene.geometry[next(iter(scene.geometry))].vertices += [0.01, 0, 0]
        return scene

    monkeypatch.setattr(decoder.trimesh, "load_scene", shifted)
    with pytest.raises(ValueError, match="world position"):
        decoder.compare(*pair)
