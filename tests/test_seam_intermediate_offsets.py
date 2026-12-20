import json
from collections import Counter

from scripts.seam_intermediate_offsets import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_intermediate_translations_preserve_distinct_misses(tmp_path):
    path = tmp_path / "bundle"
    export(path)
    d = study(path)
    assert d == json.loads((ROOT/"workcell-seam-intermediate-offsets-v1.json").read_bytes())
    assert len(set(d["files"].values())) == 20
    rows = d["results"]
    assert len({(r["base"],r["mode"],r["distance_m"],r["roll_deg"]) for r in rows}) == len(rows) == 120
    assert all(not r["collapsed"] for r in rows)
    misses = [r for r in rows if r["peak"] < .25]
    assert all(r["status"] == "distinct_miss" and r["mode"] == "both_first" for r in misses)
    assert Counter(r["distance_m"] for r in misses) == {16:8,24:8,32:6,48:6}
    assert sum(0. in r["signed_separation_um"] for r in misses) == 24
    assert all(r["status"] == "detected" for r in rows if r["mode"] == "relative_first")
