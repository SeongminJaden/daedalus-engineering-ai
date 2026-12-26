import hashlib
import math

import numpy as np
from scipy.spatial.transform import Rotation

from projects.manipulator import embodiment_probe_fixture_mounts as study


def test_fixture_rotation_and_local_seat_separation():
    baseline=study.target_rotation(45,-30,0)
    tilted=study.target_rotation(45,-30,15)
    np.testing.assert_allclose(baseline[:,0],[math.sqrt(3/8), math.sqrt(3/8), .5],atol=1e-12)
    np.testing.assert_allclose(baseline.T@tilted,Rotation.from_euler("y",15,degrees=True).as_matrix(),atol=1e-12)


def test_full_roster_and_controls():
    report=study.audit()
    assert report["common_eligible_mounts"]==[]
    parent=study.prior.seat.data.dataset.pinned(study.prior.seat.data.dataset.ROOT/study.prior.PARENT[0],study.prior.PARENT[1])
    for wall,design in report["designs"].items():
        for row,src in zip(design["mounts"]["original"]["rows"],parent["designs"][wall]["cases"],strict=True):
            assert row["screen"]==src["pose_candidate"]
        assert len(design["mounts"])==3
        for mount in design["mounts"].values():
            assert [r["local_pitch_deg"] for r in mount["rows"]]==[0,15] and not mount["eligible"]
            for row in mount["rows"]:
                s=row["screen"]
                assert len(s["pairs"])==10 and any(p["status"]=="positive_material_overlap" for p in s["pairs"])
                assert s["stress_pa"]>95000 and s["checks"]["orientation"] and s["checks"]["position"]
    assert hashlib.sha256(study.prior.seat.data.dataset.prior.encoded(report).encode()).hexdigest()==(
        "ce9a22b54f4c6bb2e25e7a533226b9064a968196774e94f57e5d66248e607d71")


def test_missing_or_failed_seat_disqualifies_mount():
    rows=[dict(local_pitch_deg=p,screen={"eligible":True}) for p in (0,15)]
    assert study.qualifies(rows) and not study.qualifies(rows[:1])
    rows[1]["screen"]["eligible"]=False
    assert not study.qualifies(rows)
