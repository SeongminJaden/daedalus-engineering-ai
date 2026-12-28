from scripts import web_400_delivery as study
from scripts.prepare_mirrored_jaws import build
from scripts.web_pcb_cell import build as pcb


def test_instanced_and_baked_geometry_have_equal_expanded_counts():
    for mode in ("mirrored", "baked"):
        row = study.measure(build(mode))
        assert row["triangles"] == 40
        assert row["position_entries"] == row["exact_xyz"] == 24
        assert row["images"] == []


def test_embedded_image_payload():
    row = study.measure(pcb())
    assert row["triangles"] == 2978
    assert row["images"] == [dict(bytes=row["image_bytes"], pixels=1920*1200)]
    assert 0 < row["image_bytes"] < row["file_bytes"]
