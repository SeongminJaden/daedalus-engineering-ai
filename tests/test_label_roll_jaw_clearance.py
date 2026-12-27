import numpy as np
import pytest

from scripts.prepare_animated_slide import encode, parse
from scripts.review_label_roll_jaw_clearance import JAWS, build, compare


def shifted_jaw():
    doc, data = parse(build())
    node = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == JAWS[1])
    clip = doc["animations"][0]
    channel = next(c for c in clip["channels"] if c["target"]["node"] == node)
    accessor = doc["accessors"][clip["samplers"][channel["sampler"]]["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    binary = bytearray(data)
    xyz = np.frombuffer(binary, dtype="<f4", count=accessor["count"]*3,
                        offset=view.get("byteOffset", 0)+accessor.get("byteOffset", 0)).reshape(-1, 3)
    xyz[:, 0] -= .060
    accessor["min"], accessor["max"] = xyz.min(axis=0).tolist(), xyz.max(axis=0).tolist()
    return encode(doc, bytes(binary))


def test_identity_and_inward_motion():
    same = compare(build())
    assert same["status"] == "compared" and not same["lost_separation"]
    assert all(abs(d) < 1e-8 for d in same["delta_mm"].values())
    moved = compare(shifted_jaw())
    assert moved["lost_separation"] == [JAWS[1]]
    assert moved["delta_mm"][JAWS[1]] == pytest.approx(-60, abs=.001)
    assert moved["delta_mm"][JAWS[0]] == pytest.approx(0)


def test_static_and_unsupported_contract():
    doc, data = parse(build())
    doc.pop("animations")
    frozen = compare(encode(doc, data))
    assert frozen["status"] == "compared"
    assert frozen["candidate"][JAWS[0]]["channels"] == ["static", "static"]
    doc, data = parse(build())
    doc["animations"].append(doc["animations"][0])
    assert compare(encode(doc, data))["status"] == "unresolved"


def test_receipt_review_opt_in():
    from scripts import review_label_roll_texture_receipt as receipt
    from tests.test_label_roll_texture_receipt import bound

    source = build()
    result = receipt.review(bound(source, "web"), source, "web", jaw_clearance=True)
    assert result["jaw_clearance"]["status"] == "compared"
    assert result["jaw_clearance"]["lost_separation"] == []
