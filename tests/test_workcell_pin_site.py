import json
import re

from scripts.build_project_site import ROOT, render


def test_diameter_sweep_uses_measured_clearances_in_placement_order():
    html = render()
    archive = json.loads((ROOT/"docs/physical_ai/workcell-comparison-400.json").read_bytes())
    values = json.loads(re.search(r'id="pin-data">([^<]+)</script>', html).group(1))
    assert 'step="1" value="19960"' in html
    for row, role in zip(values, ("source", "local", "candidate"), strict=True):
        part = archive[role]["bushings"]
        assert row == [part["radial_gap_um"][f"bushing-{t}-{s}"] for t in range(4) for s in range(9)]
        assert sum(v > 0 for v in row) == part["positive_gaps"]
    assert sum(v > -230 for v in values[2]) == 10
