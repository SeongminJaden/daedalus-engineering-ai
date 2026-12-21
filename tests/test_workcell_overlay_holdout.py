import json

import pytest

from scripts.workcell_overlay_holdout import FILE, PARENT, ROOT, read, study


def test_frozen_overlay_on_disjoint_phases():
    d, blob = study()
    assert d == json.loads((ROOT/"workcell-web-400-overlay-holdout.json").read_bytes())
    assert blob == read(FILE, d["overlay_sha256"])
    assert len(blob) == d["overlay_bytes"] < d["full_bytes"]
    prior = json.loads(read("workcell-web-400-coupled-pitch.json", PARENT))
    for pitch in (2.5, 5):
        def phases(data):
            return {(x % pitch, z % pitch) for x, z in data["origins_um"]}

        assert len(phases(d)) == 25
        assert phases(d).isdisjoint(phases(prior))
    failures = d["failures"]
    assert len(d["selected"]) == 14 and sorted(failures["export"]) == d["selected"]
    assert sum(len(v) for reasons in failures["export"].values() for v in reasons.values()) == 346
    assert not failures["full"] and not failures["overlay"]
    witness = d["largest_shift"]
    assert witness["worst_shift_um"] == pytest.approx(witness["shift_um"]+28)
    assert witness["worst_shift_um"] <= 80
