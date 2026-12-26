import json

import pytest

from scripts import compare_complex_pbr_factors as study
from scripts.prepare_animated_slide import parse, encode


def test_control_and_identity():
    result = study.control()
    assert result == json.loads((study.source.ROOT / "complex-pbr-factor-control-v1.json").read_text())
    row = result["result"]
    assert row["changed_nodes"] == ["bushing-0-0"]
    assert row["nodes"]["bushing-0-0"]["metallic_delta"] == -1
    assert row["nodes"]["bushing-0-0"]["roughness_delta"] == -.7
    name = next(iter(study.source.PINS))
    raw = study.source.source_bytes(name)
    assert study.compare(name, raw)["changed_nodes"] == []


def test_invalid_factor_is_not_silently_defaulted():
    name = next(iter(study.source.PINS))
    doc, data = parse(study.changed_control(study.source.source_bytes(name)))
    doc["materials"][-1]["pbrMetallicRoughness"]["roughnessFactor"] = 2
    with pytest.raises(ValueError, match="PBR factor"):
        study.compare(name, encode(doc, data))
