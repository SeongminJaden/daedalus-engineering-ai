import json
import pytest
from projects.manipulator import embodiment_demo_pose_drive_witness as m


def test_archive_bytes_and_source_join():
    d=m.study()
    path=m.drive.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-drive-witness-v1.json"
    assert path.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    original=m.drive.wall.payload.load(m.PARENT,m.SHA)
    assert len(d["cases"])==12 and sum(len(c["retained_points"]) for c in d["cases"])==31
    assert all(c["trace_sha256"]==o["trace_sha256"] and c["full_trace_frontier"] is None
               for c,o in zip(d["cases"],original["cases"],strict=True))


def test_witness_speeds_from_time_derivative_and_catalog_maxima():
    d=m.study()
    wall=m.drive.wall
    src=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    for c in d["cases"]:
        route=next(s for s in src["cases"] if s["change_m"]==c["change_m"])
        for row in c["retained_points"]:
            i=row["interval"]
            q0,q1=[r["solution"]["q_rad"][1] for r in route["records"][i:i+2]]
            t0,t1=[k["t_s"] for k in src["knots"][i:i+2]]
            def q(t):
                u=(t-t0)/(t1-t0)
                return q0+(q1-q0)*(6*u**5-15*u**4+10*u**3)
            h=1e-6
            t=row["time_s"]
            assert row["signed_rad_s"]==pytest.approx((q(t+h)-q(t-h))/(2*h),abs=3e-10)
        for pid,r in c["comparisons"].items():
            coords=r["witness_coordinates"]
            p=d["parts"][pid]
            assert coords==[(row["abs_nm"]/p["nominal_torque_nm"],row["abs_rad_s"]/p["nominal_speed_rad_s"])
                            for row in c["retained_points"]]
            assert max(x for x,y in coords)==r["separate_route_peak_torque_fraction"]
            assert max(y for x,y in coords)<=r["separate_route_peak_speed_fraction"]


def test_maximal_ties_and_contradictory_samples():
    assert m.maximal([(1,1),(2,1),(1,2),(2,1)])==[1,2,3]
    record=dict(interval=0,fraction=.5,time_s=.75,shoulder_signed_nm=2.,shoulder_abs_nm=2.)
    knots=[dict(t_s=0.),dict(t_s=1.)]
    rows=[{"solution":{"q_rad":[0.,x]}} for x in (0.,1.)]
    with pytest.raises(ValueError,match="Inconsistent"):
        m.points({"peaks":{"torque":record}},rows,knots)
