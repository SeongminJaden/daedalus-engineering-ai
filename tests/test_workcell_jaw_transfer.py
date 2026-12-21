import json

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_transfer import study


def test_fixed_selection_and_residual_failure_sets():
    d = study()
    assert d == json.loads((ROOT/"workcell-web-400-jaw-transfer.json").read_bytes())
    assert len(d["selected"]) == 7 and "bushing-3-2" not in d["selected"]
    for row in d["rows"]:
        for name, counts in row["passes"].items():
            sites = row["failures"][name]
            for i, count in enumerate(counts):
                assert count == 36-sum(i in indices for r in sites.values() for indices in r.values())
        for n in row["failures"]["export"].keys() | row["failures"]["full"].keys():
            source = "full" if n in d["selected"] else "export"
            assert row["failures"]["selective"].get(n) == row["failures"][source].get(n)
        if row["error_um"] in (8, 10):
            assert row["failures"]["selective"] == {"bushing-3-2":{"travel_limit":list(range(25))}}
        if row["error_um"] == 14:
            assert sum(row["passes"]["full"]) == 333
            assert all(set(r) == {"no_pin"} for r in row["failures"]["full"].values())
