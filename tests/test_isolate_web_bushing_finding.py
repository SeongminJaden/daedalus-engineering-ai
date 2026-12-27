import copy

import numpy as np
import pytest

from scripts import isolate_web_bushing_finding as study
from scripts import study_workcell_bore_section_control as bore
from scripts import study_workcell_surface_retessellation as retess


@pytest.fixture(scope="module")
def source():
    return study.material.build()[0]


def receipt(source, candidate):
    return dict(schema="daedalus.workcell_bushing_receipt.v1", track="WEB", status="completed",
                source_sha256=study.material.digest(source), output_sha256=study.material.digest(candidate),
                settings_sha256=study.material.digest(b"synthetic"), run_id="synthetic", build="synthetic")


def test_compact_leaf_preserves_clearance_and_texture(source):
    name = study.material.texture.bank.NAMES[0]
    doc, binary = study.material.parse(source)
    vertices = study.material.binding(doc, binary, name)[0].reshape(-1, 3).astype(float)
    center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    candidate = bore.contract(retess.retessellate(source, name), name, center)
    result, a, b = study.review(receipt(source, candidate), source, candidate, name)
    assert len(a) < len(source) / 10 and len(b) < len(candidate) / 4
    assert result["source_sections"][0]["clearance_um"] > 0
    assert result["output_sections"][0]["clearance_um"] < 0
    for original, isolated in ((source, a), (candidate, b)):
        d, raw = study.material.parse(isolated)
        assert len(d["nodes"]) == len(d["meshes"]) == 1 and "animations" not in d
        old = study.material.binding(*study.material.parse(original), name)
        new = study.material.binding(d, raw, name)
        assert all(np.array_equal(x, y) for x, y in zip(old, new, strict=True))
    assert not result["service_provenance_verified"]


def test_reject_animated_or_transformed_leaf(source):
    name = study.material.texture.bank.NAMES[0]
    doc, binary = study.material.parse(source)
    index = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == name)
    animated = copy.deepcopy(doc)
    animated.setdefault("animations", []).append(dict(channels=[dict(target=dict(node=index))]))
    with pytest.raises(ValueError, match="Animated"):
        study.isolate(study.material.encode(animated, binary), name)
    doc["nodes"][index]["translation"] = [1, 0, 0]
    with pytest.raises(ValueError, match="identity"):
        study.isolate(study.material.encode(doc, binary), name)


def test_mismatched_receipt_rejected_before_extraction(source):
    r = dict(receipt(source, source), output_sha256="0" * 64)
    with pytest.raises(ValueError, match="receipt"):
        study.review(r, source, source, study.material.texture.bank.NAMES[0])


def test_material_witness_survives_isolation(source):
    from scripts import study_workcell_material_patch_coverage as patch
    name = study.material.texture.bank.NAMES[0]
    candidate = patch.fault(source)
    result, a, b = study.review(receipt(source, candidate), source, candidate, name)
    assert result["texture_witness"]["status"] == "measured"
    assert any(result["texture_witness"]["changed_channels"])
    assert study.texture.witness(study.material.binding(*study.material.parse(a), name),
                                 study.material.binding(*study.material.parse(b), name)) == result["texture_witness"]
