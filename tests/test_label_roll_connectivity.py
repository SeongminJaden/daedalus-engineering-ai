from scripts.prepare_animated_slide import encode, parse
from scripts import review_label_roll_connectivity as study


def test_uv_seams_weld_but_cut_disconnects_spool():
    identity = study.compare(study.build())
    assert identity["status"] == "compared"
    assert identity["source"][study.NAMES[0]]["components"] == 1
    assert identity["source"][study.NAMES[0]]["boundary_edges"] == 0
    assert identity["component_increases"] == []
    cut = study.compare(study.cut_control())
    assert cut["component_increases"] == [study.NAMES[0]]
    assert cut["candidate"][study.NAMES[0]]["components"] == 2
    assert cut["boundary_increases"] == [study.NAMES[0]]


def test_missing_part_is_unresolved():
    doc, data = parse(study.build())
    node = next(n for n in doc["nodes"] if n.get("name") == study.NAMES[0])
    node["name"] = "unidentified-spool"
    result = study.compare(encode(doc, data))
    assert result["status"] == "unresolved"
    assert "candidate" not in result


def test_receipt_opt_in_requires_binding():
    from scripts import review_label_roll_texture_receipt as receipt
    from tests.test_label_roll_texture_receipt import bound
    import pytest

    source = study.build()
    r = bound(source, "web")
    result = receipt.review(r, source, "web", connectivity=True)
    assert result["connectivity"]["component_increases"] == []
    r["input_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        receipt.review(r, source, "web", connectivity=True)
