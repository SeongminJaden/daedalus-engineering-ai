import json
from pathlib import Path

import numpy as np
import pytest

from scripts import prepare_web_textured_bank as texture
from scripts.prepare_animated_slide import encode, parse

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_textured_bank_reproduces():
    assert texture.audit() == json.loads((ROOT / "web-textured-bank-v1.json").read_text())


def test_uv_shift_is_detected_without_geometry_change():
    source, _ = texture.bank.choose.export.candidate()
    base = texture.bank.build(source, 12)
    textured = texture.build(base)
    doc, data = parse(textured)
    node, = [n for n in doc["nodes"] if n.get("name") == texture.bank.NAMES[0]]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    accessor = doc["accessors"][primitive["attributes"]["TEXCOORD_0"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    raw = bytearray(data)
    uv = np.frombuffer(raw, dtype="<f4", count=accessor["count"]*2,
                       offset=view["byteOffset"]).reshape(-1, 2)
    uv[:, 0] += .25
    rows = texture.inspect(base, encode(doc, bytes(raw)))
    assert rows[0]["max_circular_u_error"] > .24
    assert rows[1]["max_circular_u_error"] < 1e-6


def test_seam_split_keeps_triangle_positions_and_unwraps():
    p = np.array([[1, 0, -.01], [1, 0, .01], [1, 1, .02], [-1, 1, 0]], dtype="<f4")
    faces = np.array([[0, 1, 2]], dtype="<u4")
    out, uv, f = texture.seam_split(p, faces)
    np.testing.assert_array_equal(p[faces], out[f])
    assert np.ptp(uv[f, 0]) < .5
