import pytest
from scripts import review_beta_blend_visibility as review


def test_identity_and_opaque_control():
    source = review.study.source()
    doc, data = review.study.parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == review.study.mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    doc["materials"][primitive["material"]]["alphaMode"] = "OPAQUE"
    opaque = review.study.encode(doc, data)
    same = review.compare(source)
    changed = review.compare(opaque)
    assert all(v["mean_absolute_background_change"] == 0 for v in same["views"].values())
    assert all(v["mean_absolute_background_change"] > 0 for v in changed["views"].values())
    assert all(v["geometric_hit_changes"] == 0 for v in changed["views"].values())
    with pytest.raises(ValueError, match="receipt"):
        review.review({}, source)


def test_animated_target_is_unresolved():
    source = review.study.source()
    doc, data = review.study.parse(source)
    i, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == review.study.mask.NAME]
    doc["animations"][0]["channels"][0]["target"]["node"] = i
    with pytest.raises(ValueError, match="Animated"):
        review.surface(review.study.encode(doc, data))
