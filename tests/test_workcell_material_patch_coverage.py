import json
from pathlib import Path

import numpy as np

from scripts import study_workcell_material_patch_coverage as study


def test_patch_coverage_archive_and_sparse_blind_spot():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-material-patch-coverage-v1.json").read_text())
    assert json.loads(json.dumps(actual)) == recorded
    for node in actual["nodes"].values():
        assert node["reference"]["changed_samples"][0] == 4
        assert all(row["changed_samples"][0] == 0 for row in node["sparse"].values())
        witness = node["texture_guided_witness"]
        assert witness["changed_texels"] == 256
        assert witness["score"]["changed_samples"] == [1, 0, 0]


def test_pixel_witness_rejects_unmapped_and_handles_wrapped_u():
    uv = np.array([[[1.1, .1], [1.4, .1], [1.1, .4]]])
    assert study.pixel_witness(uv, np.array([.2, .2])) is not None
    assert study.pixel_witness(uv, np.array([.8, .8])) is None


def test_identity_has_no_texture_witness():
    source, _ = study.material.build()
    doc, data = study.material.parse(source)
    binding = study.material.binding(doc, data, study.material.texture.bank.NAMES[0])
    result = study.texture_witness(binding, binding)
    assert result == dict(changed_texels=0, texel_xy=None, score=None)
