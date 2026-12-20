from hashlib import sha256
import json

import numpy as np
import pytest

from scripts.deep_jaw_gate import compare, recover, study


def test_world_decode_and_replay(tmp_path):
    source,out = tmp_path/"source",tmp_path/"out"
    compare.bundle(source)
    report = study(source,out)
    archive = compare.ROOT/"workcell-deep-jaw-gate-v1.json"
    assert (out/"manifest.json").read_bytes() == archive.read_bytes()
    assert report == json.loads(archive.read_bytes())
    rows = report["results"]
    assert len(rows) == len({r["sha256"] for r in rows}) == 8
    assert sum(r["prior_path_verified"] is True for r in rows) == 6
    for row in rows:
        blob = (out/row["file"]).read_bytes()
        assert sha256(blob).hexdigest() == row["sha256"]
        width,boxes = recover(blob)
        assert boxes == row["bounds_xmin_xmax_zmin_zmax_m"]
        a,b = map(int,row["file"][:-4].split("-")[-2:])
        assert boxes[0][1] == np.float32(width*a/100)
        assert boxes[1][0] == np.float32(width*b/100)
        if a == b:
            assert row["difference_nm"] == pytest.approx(0.,abs=1e-10)
        else:
            assert row["decoded_nm"] is row["analytic_nm"] is None
    with pytest.raises(FileExistsError):
        study(source,out)


def test_reject_detached_gate(tmp_path):
    source,out = tmp_path/"source",tmp_path/"out"
    compare.bundle(source)
    row = study(source,out)["results"][0]
    mesh = compare.decode((out/row["file"]).read_bytes())
    parts = mesh.split(only_watertight=False,repair=False)
    gate = next(p for p in parts if len(p.faces)==12 and p.bounds[0,0]==0)
    gate.apply_translation([1e-8,0.,0.])
    import trimesh
    with pytest.raises(ValueError,match="Detached"):
        recover(trimesh.util.concatenate(parts).export(file_type="glb"))
