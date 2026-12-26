import hashlib
import math

import numpy as np
import pytest

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_probe_seat_transfer as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_paired_pose_and_static_failures(report):
    assert len(report["designs"]) == 2
    for design in report["designs"].values():
        assert [r["pitch_deg"] for r in design["cases"]] == [0,15]
        for row in design["cases"]:
            baseline = row["xyz_control"]
            alternative = row["pose_candidate"]
            assert {k for k,v in baseline["checks"].items() if not v} == {"orientation"}
            assert {k for k,v in alternative["checks"].items() if not v} == {"stress","nonadjacent_stock"}
            assert len(alternative["pairs"]) == 10 and not alternative["eligible"]
    assert hashlib.sha256(study.data.dataset.prior.encoded(report).encode()).hexdigest() == (
        "fb5de774ba1331c88bc8eafaf1c305c582de82d297cbcdebe6f444933c1c578f")


def test_tilt_against_fk_and_actual_seed(report):
    from projects.manipulator import embodiment_key_tray_20tick as sim
    name, sha = study.data.horizon.PINS["4.1"]
    source = study.data.dataset.pinned(study.data.dataset.ROOT/name, sha)
    row = report["designs"]["4.1"]["cases"][1]
    bc = sim.source.radial.bc
    arm = sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.1))
    transform = forward_kinematics(arm,row["pose_candidate"]["q_rad"]).tool
    theta = math.radians(15)
    np.testing.assert_allclose(transform[:3,0],[math.cos(theta),0,-math.sin(theta)],atol=1e-10)
    np.testing.assert_allclose(transform[:3,3],source["legs"][0]["policy"]["command_m"],atol=1e-10)
    assert row["ik"]["seed_q_rad"] == source["release"]["q_rad"]


def test_reject_changed_target_before_reusing_query(monkeypatch):
    monkeypatch.setitem(study.TASK,"center_m",[.444,.175,.031])
    with pytest.raises(ValueError,match="approved query"):
        study.audit()
