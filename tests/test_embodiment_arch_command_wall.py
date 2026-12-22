import json

import pytest

from projects.manipulator import embodiment_arch_command_wall as wall


def test_reproduce_paired_wall_evidence():
    data = json.loads((wall.previous.adapter.ROOT/"embodiment-arch-command-wall-v1.json").read_text())
    assert wall.study()==data
    parent=wall.family.base.retime.policy.segments.load(*wall.SOURCE)
    case=data["variants"]["both"]
    base,thin=case["runs"]
    assert base["run"]==parent["variants"]["both"]["run"]
    assert thin["section"]["mass_kg"]<base["section"]["mass_kg"]
    assert thin["design_sha256"]!=base["design_sha256"]
    assert [s["time_s"] for s in base["run"]["sites"]]==[s["time_s"] for s in thin["run"]["sites"]]
    assert base["peak_requested_nm"]!=thin["peak_requested_nm"]
    assert all(r["run"] is None for r in data["variants"]["unreachable_control"]["runs"])


def test_changed_policy_sequence_rejected():
    load=wall.family.base.retime.policy.segments.load
    src=load(*wall.previous.lineage.SOURCE)
    parent=load(*wall.SOURCE)["variants"]["both"]
    rows=src["groups"][0]["variants"]["both"]["rows"]
    rows[1]["command_m"][0]+=.001
    with pytest.raises(ValueError,match="waypoint sequence"):
        wall.verify_pair(None,None,rows,parent)
