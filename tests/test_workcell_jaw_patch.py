import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_patch import study


def test_contact_replacement_only_recovers_the_two_targeted_sites():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-jaw-patch.json").read_bytes())
    sites = data["targets_um"]
    assert set(sites) == {"bushing-2-0", "bushing-2-2"}
    for t in sites.values():
        assert np.max(abs(np.subtract(t["source"], t["layer"]))) < .02
        assert np.max(abs(np.subtract(t["export"], t["layer"]))) > 150
    screens = data["screens"]
    assert screens["source"]["passes_by_origin"] == [36]*25
    assert screens["export"]["passes_by_origin"] == [29]*25
    assert screens["patched"]["passes_by_origin"] == [31]*25
    assert screens["patched"]["failed_sites"] == {
        name:reason for name,reason in screens["export"]["failed_sites"].items() if name not in sites}
