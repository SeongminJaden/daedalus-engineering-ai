import json

from scripts.workcell_coupled_pitch import study
from scripts.workcell_jaw_center import ROOT


def test_nested_grids_and_fixed_selection():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-coupled-pitch.json").read_bytes())
    failures = {}
    for row in data["rows"]:
        key = row["jaw_pitch_um"], row["pin_pitch_um"]
        cases = failures[key] = {}
        for mode, sites in row["failures"].items():
            cases[mode] = {(name, i) for name, reasons in sites.items()
                           for ids in reasons.values() for i in ids}
            assert len(cases[mode]) == 900-sum(row["passes"][mode])
        if key[1] == 2.5:
            assert not cases["full"]
            assert cases["selective"] == {x for x in cases["export"] if x[0] not in data["selected"]}
    for mode in ("export", "selective", "full"):
        for mixed in ((2.5, 5), (5, 2.5)):
            assert failures[2.5, 2.5][mode] <= failures[mixed][mode] <= failures[5, 5][mode]
    assert len(failures[2.5, 2.5]["selective"]) == 158
    assert len({s for s, _ in failures[5, 2.5]["export"]}) == 14
