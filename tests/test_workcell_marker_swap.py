import json

import numpy as np
import pytest

from scripts import workcell_marker_swap as swap


def test_identical_control_and_digest_guard():
    source = (swap.ROOT/"complex-workcell-001.glb").read_bytes()
    with pytest.raises(ValueError, match="digest"):
        swap.study(source)
    result = swap.study(source, candidate=True)
    assert not result["matches_web_400"]
    assert len(result["rows"]) == 40
    for row in result["rows"]:
        assert row["target"] not in row["markers"]
        assert len(set(row["gaps_um"])) == 1 and row["gaps_um"][0] > 0


def test_only_commands_using_modified_marker_change(monkeypatch):
    source = (swap.ROOT/"complex-workcell-001.glb").read_bytes()
    real = swap.centres
    calls = []
    def altered(raw, keys):
        points = real(raw, keys)
        if calls:
            points[keys.index("bushing-0-0"), 0] += .0002
        calls.append(True)
        return points
    monkeypatch.setattr(swap, "centres", altered)
    rows = swap.study(source, candidate=True)["rows"]
    for row in rows:
        a,b,c,d = row["gaps_um"]
        assert a == c and b == d
        assert (a != b) == ("bushing-0-0" in row["markers"])


def test_export_matches_calibration_control_and_joint_losses():
    run = json.loads((swap.ROOT/"workcell-marker-swap-v1.json").read_bytes())
    archive = json.loads((swap.ROOT/"workcell-radial-validation-v1.json").read_bytes())
    for key in ("visual_sha256", "collision_sha256", "source_sha256", "diameter_mm"):
        assert run[key] == archive[key]
    control, = (r for r in archive["cases"] if r["second_radius"] < .7 and not any(r["errors_um"]))
    assert run["coefficients_um"] == control["coefficients_um"]
    a,b,c,d = np.array([r["gaps_um"] for r in run["rows"]]).T > 0
    assert a.sum() == control["source"]["clear"] == 40
    assert d.sum() == control["visual"]["clear"] == 2
    assert (b & c & ~d).sum() == 6
    assert (~b & ~c & ~d).sum() == 7
    assert (d & (b ^ c)).sum() == 2
