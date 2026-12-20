import json

import pytest

from scripts.deep_jaw_compare import ROOT, bundle, decode, measure, study, surface_key, variant


def test_reordering_and_closure(tmp_path):
    source = tmp_path/"sources"
    bundle(source)
    report = study(source)
    assert report == json.loads((ROOT/"workcell-deep-jaw-compare-v1.json").read_bytes())
    assert len(report["results"]) == 5
    closed = report["results"][0]["source"]["surface_sha256"]
    for row in report["results"]:
        ref,other = row["source"],row["candidate"]
        assert ref["sha256"] != other["sha256"]
        assert ref["indexed_components"] == other["indexed_components"] == 3
        assert ref["triangles"] == other["triangles"] == 36
        if row["operation"] == "reordered":
            assert ref["surface_sha256"] == other["surface_sha256"]
            assert row["change_um"] == [0.]*3
        else:
            assert other["surface_sha256"] == closed != ref["surface_sha256"]
            assert row["change_um"] == pytest.approx([-row["source_um"]]*3)


def test_reject_changed_source_and_missing_plane(tmp_path):
    source = tmp_path/"sources"
    bundle(source)
    path = source/"jaw-2um.glb"
    blob = path.read_bytes()
    path.write_bytes(variant(blob,1.))
    with pytest.raises(ValueError,match="source bytes"):
        study(source)
    mesh = decode(blob)
    key = surface_key(mesh)
    mesh.invert()
    assert key != surface_key(mesh)
    mesh.apply_translation([0,1e-6,0])
    with pytest.raises(ValueError,match="front section"):
        measure(mesh.export(file_type="glb"))
