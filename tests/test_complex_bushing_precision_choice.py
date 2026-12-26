import pytest

from scripts import select_complex_bushing_precision as choice
from scripts.prepare_animated_slide import parse


def test_rule_selects_first_eligible_or_retains_source():
    ref = {"a": {"components": 1}, "b": {"components": 1}}
    options = {bits: {name: dict(unresolved=0, changed_sign=0, max_metric_delta_um=2.,
                                 topology={"components": 1}) for name in ref}
               for bits in choice.BITS}
    options[10]["a"]["changed_sign"] = 1
    options[12]["a"]["max_metric_delta_um"] = 6.
    options[14]["b"]["topology"] = {"components": 2}
    for bits in choice.BITS:
        options[bits]["b"]["unresolved"] = 1
    rows = choice.choose(ref, options)
    assert [r["selected_bits"] for r in rows] == [14, None]


def test_assembly_keeps_distinct_precision_and_source_fallback():
    raw = choice.source.source_bytes(choice.SOURCE)
    variants = {bits: choice.quantize.quantize(raw, bits)[0] for bits in (12, 14)}
    decisions = [dict(node="bushing-0-0", selected_bits=12),
                 dict(node="bushing-0-1", selected_bits=14),
                 dict(node="bushing-0-2", selected_bits=None)]
    candidate = choice.assemble(raw, variants, decisions)

    def positions(blob, node):
        doc, binary = parse(blob)
        n, = [n for n in doc["nodes"] if n.get("name") == node]
        primitive, = doc["meshes"][n["mesh"]]["primitives"]
        acc = doc["accessors"][primitive["attributes"]["POSITION"]]
        view = doc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0)
        return binary[start:start + view["byteLength"]]

    for row in decisions:
        bits = row["selected_bits"]
        assert positions(candidate, row["node"]) == positions(variants[bits] if bits else raw, row["node"])


def test_full_choice_preserves_sampled_constraints():
    report, _ = choice.run()
    assert report["verified_changed_sign"] == report["verified_unresolved"] == 0
    assert report["max_metric_delta_um"] <= choice.MAX_DELTA_UM
    assert len(report["decisions"]) == 36
    assert all(r["selected_bits"] in choice.BITS or r["selected_bits"] is None for r in report["decisions"])
