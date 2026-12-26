import hashlib
import json

import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse
from scripts.screen_complex_bushing_quantization import quantize


def test_quantization_is_bounded_and_preserves_nonposition_data():
    raw = source_bytes("complex-workcell-001.glb")
    coarse, shift = quantize(raw, 10)
    fine, fine_shift = quantize(raw, 16)
    assert 0 < fine_shift < shift < .0001
    before, original = parse(raw)
    after, changed = parse(coarse)
    assert before["nodes"] == after["nodes"]
    assert before["meshes"] == after["meshes"]
    allowed = set()
    for node in before["nodes"]:
        if node.get("name", "").startswith("bushing-"):
            primitive, = before["meshes"][node["mesh"]]["primitives"]
            acc = before["accessors"][primitive["attributes"]["POSITION"]]
            view = before["bufferViews"][acc["bufferView"]]
            allowed.update(range(view.get("byteOffset", 0), view.get("byteOffset", 0)+view["byteLength"]))
    assert all(i in allowed for i, (a, b) in enumerate(zip(original, changed, strict=True)) if a != b)
    report = json.loads((ROOT / "complex-bushing-quantization-v1.json").read_text())
    expected = next(c for c in report["cases"] if c["source"] == "complex-workcell-001.glb"
                    and c["bits_per_axis"] == 16)
    assert hashlib.sha256(fine).hexdigest() == expected["candidate_sha256"]
    with pytest.raises(ValueError, match="bit depth"):
        quantize(raw, 8)
