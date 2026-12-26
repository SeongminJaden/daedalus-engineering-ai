import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_web_bushing_instances as inst
from scripts.prepare_animated_slide import parse, encode


def test_archive_and_error_limits():
    report = inst.audit()
    assert report == json.loads(Path("docs/physical_ai/web-bushing-instances-v1.json").read_text())
    assert report["bytes_saved"] > 0
    assert all(r["max_parent_vertex_error_m"] <= inst.TOL_M for r in report["nodes"])
    assert all(r["max_uv_error"] <= inst.TOL_UV for r in report["nodes"])


def test_reject_animated_target():
    source, _ = inst.bank.bank.choose.export.candidate()
    base = inst.compact.compact(inst.bank.build(inst.bank.bank.build(source, 12)))
    doc, data = parse(base)
    target = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == inst.bank.bank.NAMES[0])
    doc.setdefault("animations", []).append(dict(channels=[dict(target=dict(node=target, path="translation"))]))
    with pytest.raises(ValueError, match="Animated"):
        inst.instance(encode(doc, data))


def test_shared_mesh_preserves_parent_space_vertices():
    source, _ = inst.bank.bank.choose.export.candidate()
    base = inst.compact.compact(inst.bank.build(inst.bank.bank.build(source, 12)))
    candidate, _ = inst.instance(base)
    a, ad = parse(base)
    b, bd = parse(candidate)
    mesh_ids = set()
    for name in inst.bank.bank.NAMES[:12]:
        na, = [n for n in a["nodes"] if n.get("name") == name]
        nb, = [n for n in b["nodes"] if n.get("name") == name]
        mesh_ids.add(nb["mesh"])
        pa, = a["meshes"][na["mesh"]]["primitives"]
        pb, = b["meshes"][nb["mesh"]]["primitives"]
        av = inst.bank.accessor(a, ad, pa["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
        bv = inst.bank.accessor(b, bd, pb["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
        error = np.linalg.norm(av-(bv+nb.get("translation", [0, 0, 0])), axis=1)
        assert error.max() <= inst.TOL_M
        assert pa["material"] == pb["material"]
    assert len(mesh_ids) == 1
