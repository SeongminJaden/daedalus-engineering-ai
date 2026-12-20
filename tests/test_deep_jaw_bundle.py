import json

import pytest

from scripts.deep_jaw_bundle import ROOT, bundle, inspect


def test_export_and_independent_readback(tmp_path):
    dest = tmp_path/"controls"
    expected = json.loads((ROOT/"workcell-deep-jaw-bundle-v1.json").read_bytes())
    assert bundle(dest) == bundle(dest,verify=True) == expected
    with pytest.raises(FileExistsError):
        bundle(dest)
    data = (dest/"jaw-2um.glb").read_bytes()
    with pytest.raises(ValueError,match="registration"):
        inspect(data,1)
    (dest/"jaw-1um.glb").write_bytes(data)
    with pytest.raises(ValueError,match="source bytes"):
        bundle(dest,verify=True)


def test_changed_manifest_fails(tmp_path):
    dest = tmp_path/"controls"
    report = bundle(dest)
    assert len({r["sha256"] for r in report["files"].values()}) == 3
    for w in range(3):
        row = report["files"][f"jaw-{w}um.glb"]
        assert row["gap_um"] == pytest.approx(w)
        assert row["minimum_backing_depth_um"] > 1
        assert row["indexed_components"] == 3
    (dest/"manifest.json").write_text("{}")
    with pytest.raises(ValueError,match="Manifest"):
        bundle(dest,verify=True)
