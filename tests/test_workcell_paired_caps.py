import json

import pytest

from scripts.workcell_paired_caps import ROOT, command_slack, study


def test_identity_and_reference_uncertainty():
    for angle in (-1., float("nan"), 2.):
        with pytest.raises(ValueError):
            command_slack(None, [], angle)
    saved = json.loads((ROOT/"workcell-paired-caps-v1.json").read_bytes())
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert saved["matches_web_400"] and not live["matches_web_400"]
    for a,b,c in zip(live["cases"][:2], live["cases"][2:], saved["cases"][:2], strict=True):
        assert a == dict(b,scene="source") == c


def test_tray_cap_does_not_transfer_to_the_cell():
    saved = json.loads((ROOT/"workcell-paired-caps-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-chord-allowance-v1.json").read_bytes())
    for key in ("visual_sha256", "source_sha256", "collision_sha256"):
        assert saved[key] == prior[key]
    for exact, bar, old in zip(saved["cases"][::2], saved["cases"][1::2], prior["results"][::2], strict=True):
        assert bar["commands"] == 20 and bar["cap_um"] < exact["cap_um"]
        assert bar["clear_um"] < bar["loss_um"] < bar["tray2_clear_um"]
        assert bar["tray2_clear_um"] == pytest.approx(old["clear_um"], abs=1e-8)
        checks = {v["chord_um"]:v for v in bar["checks"]}
        assert checks[12.03]["minimum_um"] > .5
        assert checks[12.04]["minimum_um"] < .5 < checks[12.04]["tray2_minimum_um"]
        assert checks[12.04]["failures"] == [["0",5]]
        assert len(checks[12.25]["failures"]) == 8
        assert all(v["minimum_um"] > 0 for v in bar["checks"])
