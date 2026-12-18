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


def test_entry_panel_tracks_verified_axis_pairs():
    import pytest
    from scripts.build_project_site import entry_limits

    archive = json.loads((ROOT/"docs/physical_ai/workcell-bore-entry-v1.json").read_bytes())
    limits = json.loads(re.search(r'id="entry-data">([^<]+)</script>', render()).group(1))
    keys = [f"bushing-{t}-{s}" for t in range(4) for s in range(9)]
    for row, axis in zip(limits, ("source", "visual"), strict=True):
        for key, bracket in zip(keys, row, strict=True):
            assert bracket == next(c["depth_bracket_mm"] for c in archive["cases"]
                                   if c["axis"] == axis and c["name"] == key)
        for record in archive["counts"][axis]:
            assert sum(b is None or record["depth_mm"] <= b[0] for b in row) == record["clear"]
    with pytest.raises(ValueError, match="Unexpected"):
        entry_limits(archive, "wrong", keys)
    archive["cases"].append(archive["cases"][0])
    with pytest.raises(ValueError, match="repeated"):
        entry_limits(archive, archive["visual_sha256"], keys)
