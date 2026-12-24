import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_waypoint_gravity_work as work

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-waypoint-gravity-work-v1.json"


def test_regeneration_and_conservative_work_identity():
    data = work.study()
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    assert encoded.encode() == ARCHIVE.read_bytes()
    for case in data["cases"].values():
        assert abs(case["signed_work_minus_potential_j"]) < 0.00006
        assert abs(case["signed_work_minus_potential_j"]) < abs(case["coarse"]["signed_j"]-data["potential_change_j"])
        assert case["fine"]["positive_j"] + case["fine"]["negative_j"] == pytest.approx(case["fine"]["signed_j"])


def test_paired_geometry_and_effort():
    data = json.loads(ARCHIVE.read_bytes())
    direct, detour = (data["cases"][name] for name in ("straight", "detour"))
    for index in (0, -1):
        assert direct["legs"][index][index]["q_sha256"] == detour["legs"][index][index]["q_sha256"]
    assert data["gate"] == "abstained"
    assert data["stock_controls"]["straight"]["counts"]["positive_material_overlap"] == 2
    assert data["stock_controls"]["detour"]["minimum_mm"] == 0.31546486
    assert detour["fine"]["positive_j"]-direct["fine"]["positive_j"] == pytest.approx(0.09048789)
    assert detour["peak_abs_nm"][1] > direct["peak_abs_nm"][1]


def test_signed_joint_work_on_reversed_segment():
    a = dict(q_rad=[0.]*6, holding_nm=[1.,-2.,0.,0.,0.,0.])
    b = dict(q_rad=[2.,2.,0.,0.,0.,0.], holding_nm=a["holding_nm"])
    forward = work.integrate([[a,b]], 1)
    reverse = work.integrate([[b,a]], 1)
    assert (forward["positive_j"], forward["negative_j"]) == (2.,-4.)
    assert (reverse["positive_j"], reverse["negative_j"]) == (4.,-2.)
