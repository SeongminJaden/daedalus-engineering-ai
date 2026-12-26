import hashlib
import math

from projects.manipulator import embodiment_probe_seat_seed_search as study


def test_roster_controls_endpoints_and_byte_regeneration():
    report=study.audit()
    parent=study.seat.data.dataset.pinned(study.seat.data.dataset.ROOT/study.PARENT[0],study.PARENT[1])
    for wall,design in report["designs"].items():
        for case,original in zip(design["cases"],parent["designs"][wall]["cases"],strict=True):
            rows=case["attempts"]
            assert len(rows)==4 and case["selected"] is None
            assert rows[0]["screen"]==original["pose_candidate"]
            seed=rows[0]["seed_rad"]
            for i,j,delta in [(1,4,-.7),(2,4,.7),(3,2,-2*seed[2])]:
                q=rows[i]["seed_rad"]
                assert math.isclose(q[j]-seed[j],delta)
                assert all(q[k]==seed[k] for k in range(6) if k!=j)
            for row in rows:
                assert set(row["failures"])=={"stress","nonadjacent_stock"}
                assert row["screen"]["stress_pa"]>95000
                assert len(row["screen"]["pairs"])==10
                assert any(p["status"]!="positive_gap" for p in row["screen"]["pairs"])
    actual=study.seat.data.dataset.prior.encoded(report).encode()
    assert hashlib.sha256(actual).hexdigest()=="4f39b98c96d4efc1152e2480c13efea64d027a563bbb6da467b8d183b5ed6b6f"


def test_shorter_failed_attempt_excluded_and_ties_deterministic():
    base=dict(screen={"eligible":True},joint_distance_rad=.5,failures=[])
    blocked=dict(base,name="short",joint_distance_rad=.1,failures=["stress"])
    assert study.select([blocked]) is None
    assert study.select([dict(base,name="z"),blocked,dict(base,name="a")])["name"]=="a"
    assert study.attempt("outside",[0]*6,[0]*6,None,None)["failures"]==["seed_limits"]
