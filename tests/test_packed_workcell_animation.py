import json
from pathlib import Path

import pytest

from scripts import check_packed_workcell_animation as study


def test_registered_animation_matches_pinned_report():
    source, frozen = study.build()
    packed, _ = study.pack(source)
    result = study.compare(source, packed)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/packed-workcell-animation-v1.json"
    assert result == json.loads(path.read_text())
    assert len(result["rows"]) == 2
    assert all(row["travel_m"] > .029 and row["max_sample_error_m"] == 0 for row in result["rows"])
    with pytest.raises(ValueError, match="one animation"):
        study.tracks(frozen)


def test_changed_animation_is_rejected():
    from scripts.prepare_animated_slide import parse, encode

    source, _ = study.build()
    packed, _ = study.pack(source)
    doc, binary = parse(packed)
    clip = doc["animations"][0]
    accessor = doc["accessors"][clip["samplers"][0]["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    data = bytearray(binary)
    import struct
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    struct.pack_into("<f", data, offset, .01)
    with pytest.raises(ValueError):
        study.compare(source, encode(doc, bytes(data)))
