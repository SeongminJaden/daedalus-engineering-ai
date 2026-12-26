import copy

import pytest

from scripts.audit_packed_workcell_layout import audit
from scripts.pack_workcell_bushing_positions import pack
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


@pytest.fixture(scope="module")
def pair():
    source, _ = build()
    candidate, _ = pack(source)
    return source, candidate


def test_registered_layout(pair):
    result = audit(*pair)
    assert result["targets"] == 36
    assert result["max_position_error_um"] < 1
    assert result["candidate_sha256"] == "8abd33848400c3d30388bbcea67b0f4c4fc7cf55ebad11e67d96e0952d3dc5af"


@pytest.mark.parametrize("mutation", ["stride", "bounds", "transform", "node", "extension", "motion"])
def test_rejects_corrupted_candidate(pair, mutation):
    source, candidate = pair
    doc, binary = parse(candidate)
    node = next(n for n in doc["nodes"] if n.get("name", "").startswith("bushing-"))
    ai = doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]
    a = doc["accessors"][ai]
    view = doc["bufferViews"][a["bufferView"]]
    if mutation == "stride":
        view["byteStride"] = 12
    elif mutation == "bounds":
        a["max"][0] += 1
    elif mutation == "transform":
        node["translation"][0] += .001
    elif mutation == "node":
        node["name"] += "-changed"
    elif mutation == "extension":
        del doc["extensionsRequired"]
    else:
        doc["animations"][0]["name"] += "-changed"
    with pytest.raises(ValueError):
        audit(source, encode(doc, binary))


def test_pinned_layout_report(pair):
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/packed-workcell-layout-v1.json"
    assert audit(*pair) == json.loads(path.read_text())
