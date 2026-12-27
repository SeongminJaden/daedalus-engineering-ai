import json
from pathlib import Path

from scripts import review_workcell_texture_witness as review
from scripts import study_workcell_surface_retessellation as retess
from scripts import study_workcell_texture_witness as study


def test_texture_witness_projects_to_changed_tessellation():
    source, _ = review.material.build()
    name = review.material.texture.bank.NAMES[0]
    changed = review.coverage.fault(retess.retessellate(source, name))
    a, ab = review.material.parse(source)
    b, bb = review.material.parse(changed)
    result = review.witness(review.material.binding(a, ab, name), review.material.binding(b, bb, name))
    assert result["status"] == "measured"
    assert result["distance_m"] < review.surface.DISTANCE_M
    assert result["changed_channels"] == [True, False, False]


def test_identity_and_missing_uv_are_not_reported_as_passes():
    source, _ = review.material.build()
    doc, binary = review.material.parse(source)
    a = review.material.binding(doc, binary, review.material.texture.bank.NAMES[0])
    assert review.witness(a, a)["status"] == "no_mapped_witness"
    assert review.witness(a, (a[0], None, *a[2:]))["status"] == "unresolved"


def test_displaced_surface_is_not_scored():
    source, _ = review.material.build()
    doc, binary = review.material.parse(source)
    a = review.material.binding(doc, binary, review.material.texture.bank.NAMES[0])
    changed = review.coverage.fault(source)
    doc, binary = review.material.parse(changed)
    b = review.material.binding(doc, binary, review.material.texture.bank.NAMES[0])
    displaced = (b[0] + [0., 0., .01], *b[1:])
    assert review.witness(a, displaced)["status"] == "unmatched"


def test_registered_witness_report():
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-texture-witness-v1.json").read_text())
    assert study.audit() == recorded
    assert all(n["status"] == "measured" and n["changed_channels"] == [True, False, False]
               for n in recorded["nodes"].values())
