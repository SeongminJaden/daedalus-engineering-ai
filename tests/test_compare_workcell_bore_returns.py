import pytest

from scripts.compare_workcell_bore_returns import compare, ROOT, SOURCE_NAME
from scripts.prepare_animated_slide import parse, encode


def test_identity_and_shifted_bushing():
    original = (ROOT / SOURCE_NAME).read_bytes()
    report = compare(original, 1.)
    assert len(report["rows"]) == 36
    assert all(r["status"] == "within_screen" and abs(r["delta_um"]) < 1e-6 for r in report["rows"])
    doc, binary = parse(original)
    node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    assert "matrix" not in node
    node["translation"] = [.00003, 0, 0]
    shifted = compare(encode(doc, binary), 1.)
    row = next(r for r in shifted["rows"] if r["name"] == "bushing-0-0")
    assert row["status"] == "outside_screen" and row["delta_um"] < -29


def test_invalid_tolerance():
    with pytest.raises(ValueError):
        compare(b"", float("nan"))


def test_missing_node_and_no_section_are_unresolved():
    doc, binary = parse((ROOT / SOURCE_NAME).read_bytes())
    first, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    second, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-1"]
    first["name"] = "renamed"
    second["translation"] = [0, 1, 0]
    rows = {r["name"]: r for r in compare(encode(doc, binary), 1.)["rows"]}
    assert rows["bushing-0-0"]["status"] == "missing_node"
    assert rows["bushing-0-1"]["status"] == "unresolved_section"
    assert rows["bushing-0-1"]["delta_um"] is None
