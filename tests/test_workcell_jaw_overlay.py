import json

import numpy as np

from scripts.workcell_jaw_overlay import FILE, PARENT, ROOT, load, read, study


def test_decoded_overlay_matches_both_previous_contact_measurements():
    d, blob = study()
    assert d == json.loads((ROOT/"workcell-web-400-jaw-overlay.json").read_bytes())
    assert blob == read(FILE, d["overlay_sha256"])
    layer = load(blob)
    old = json.loads(read("workcell-web-400-jaw-patch.json", PARENT))
    assert set(layer.graph.nodes_geometry) == set(old["screens"]["export"]["failed_sites"])
    assert len(layer.geometry) == 1 and d["overlay_bytes"] < d["full_bytes"]
    for name, row in old["targets_um"].items():
        np.testing.assert_allclose(d["targets_um"][name], row["layer"], atol=1e-10, rtol=0)
    assert d["passes"]["selective"] == d["passes"]["full"] == [36]*25
    assert d["passes"]["export"] == [29]*25
