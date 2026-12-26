import hashlib

import numpy as np
import pytest

from projects.manipulator import embodiment_probe_base_translation as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_world_target_survives_each_base_translation(report):
    assert [m["base_x_mm"] for m in report["mounts"]] == [0,-50,50]
    for mount in report["mounts"]:
        x=mount["base_x_mm"] / 1000
        expected=np.array(report["world_center_m"])-[x,0,0]
        np.testing.assert_allclose(mount["target_base_m"],expected,rtol=0,atol=1e-15)
        for r in mount["rows"]:
            pose=np.array(r["world_tool"])
            np.testing.assert_allclose(pose[:3,3],report["world_center_m"],rtol=0,atol=1e-10)
            theta=np.deg2rad(r["pitch_deg"])
            np.testing.assert_allclose(pose[:3,0],[np.cos(theta),0,-np.sin(theta)],atol=1e-10)


def test_partial_gate_success_does_not_select_mount(report):
    _,far,near=report["mounts"]
    assert all(p["status"]=="positive_gap" for p in far["rows"][1]["screen"]["pairs"])
    assert not far["rows"][1]["screen"]["checks"]["stress"]
    assert near["rows"][0]["screen"]["checks"]["stress"]
    assert not near["rows"][0]["screen"]["checks"]["nonadjacent_stock"]
    assert report["eligible_offsets_mm"]==[]
    assert hashlib.sha256(study.seat.data.dataset.prior.encoded(report).encode()).hexdigest()==(
        "3c757d3537d9a0b5fd1daf3c7fbae3a332e99e7092f76b558b843b659f7e8473")
