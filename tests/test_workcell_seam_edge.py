import json

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_edge import ANGLES, EDGES, LAYOUTS, study


def test_intermediate_rolls_and_second_edge():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-edge-v1.json").read_bytes())
    old = json.loads((ROOT / "workcell-seam-roll-v1.json").read_bytes())
    assert set(ANGLES).isdisjoint(row["roll_deg"] for row in old["results"])
    assert [r["source_face"] for r in report["results"]] == list(EDGES)
    a, b = report["results"]
    assert a["center_xz_m"] != b["center_xz_m"]
    assert a["pair_sha256"] != b["pair_sha256"]
    assert [r["counts"]["stratified"] for r in (a, b)] == [29, 28]
    for edge in (a, b):
        assert len(edge["rows"]) == 16
        for layout in LAYOUTS:
            hits = [n for r in edge["rows"] if r["layout"] == layout for n in r["hits"]]
            assert len(hits) == 32 and all(0 <= n <= 32 for n in hits)
            assert sum(n > 0 for n in hits) == edge["counts"][layout]
