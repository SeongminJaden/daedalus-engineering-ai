import pytest

from scripts import review_label_roll_texture_mips as mips
from scripts import review_label_roll_texture_receipt as receipt_review
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SPOOL, build
from tests.test_label_roll_texture_receipt import bound


def test_registered_mip_control_and_bound_review():
    source = build()
    reduced = mips.reduced_control(5)
    a = mips.compare(source)
    b = receipt_review.review(bound(reduced, "web"), reduced, "web", mips=True)["mips"]
    assert a["status"] == b["status"] == "compared"
    assert a["registered_probes"] == b["registered_probes"] == 32
    assert all(not row["attenuated_probe_ids"] for view in a["views"].values() for row in view)
    assert any(19 in row["attenuated_probe_ids"] for row in b["views"]["along_slot"])
    assert not b["service_provenance_verified"]


def test_missing_uv_is_unresolved():
    doc, data = parse(build())
    node, = [n for n in doc["nodes"] if n.get("name") == SPOOL]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    del prim["attributes"]["TEXCOORD_0"]
    assert mips.compare(encode(doc, data))["status"] == "unresolved"


def test_control_rejects_invalid_level():
    with pytest.raises(ValueError):
        mips.reduced_control(-1)
