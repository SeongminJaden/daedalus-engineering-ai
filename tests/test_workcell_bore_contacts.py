import json
from hashlib import sha256

import numpy as np
import pytest

from scripts.workcell_bore_contacts import ROOT, load, planes, model_xml


def test_static_query_records_cover_both_targets():
    archive = json.loads((ROOT/"workcell-bore-contacts-v1.json").read_bytes())
    layer = (ROOT/"workcell-bushing-collision-v1.glb").read_bytes()
    assert sha256(layer).hexdigest() == archive["collision_sha256"]
    scene = load(layer)
    _, normals, support = planes(next(iter(scene.geometry.values())))
    xml = model_xml(normals, support)
    assert sha256((ROOT/"workcell-bore-v1.xml").read_bytes()).hexdigest() == archive["xml_sha256"]
    assert xml.count('type="plane"') == 128
    rows = archive["cases"]
    assert len(rows) == len({(r["name"], r["axis"]) for r in rows}) == 72
    for row in rows:
        margin = min(support - normals @ row["offset_xz_m"]) - .00998
        assert margin * 1e6 == pytest.approx(row["gap_um"], abs=1e-6)
        assert row["agrees"] and (row["contacts"] == 0) == (row["axis"] == "source")


def test_one_micrometre_on_each_side_of_contact():
    mujoco = pytest.importorskip("mujoco")
    mesh = next(iter(load((ROOT/"workcell-bushing-collision-v1.glb").read_bytes()).geometry.values()))
    _, normals, support = planes(mesh)
    model = mujoco.MjModel.from_xml_string(model_xml(normals, support))
    data = mujoco.MjData(model)
    i = np.argmin(support)
    for sign in (-1, 1):
        data.qpos[[0, 2]] = normals[i]*(support[i] - .00998 + sign*1e-6)
        mujoco.mj_forward(model, data)
        assert (data.ncon > 0) == (sign == 1)
