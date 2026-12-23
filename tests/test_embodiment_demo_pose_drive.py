import json
import math
import pytest
from projects.manipulator import embodiment_demo_pose_drive as m


def test_reproduces_archive_and_keeps_installation_unknown():
    d=m.study()
    path=m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-drive-v1.json"
    assert path.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert len({(c["wall_mm"],c["change_m"],c["payload_kg"]) for c in d["cases"]})==12
    for c in d["cases"]:
        for row in c["comparisons"].values():
            assert row["installed_torque_speed_feasibility"] is None and row["thermal_duty_feasibility"] is None


def test_exact_quintic_shoulder_speed_and_output_basis():
    d=m.study()
    src=m.wall.payload.load(m.wall.base.tracking.PARENT,m.wall.base.tracking.SHA)
    for c in d["cases"]:
        r=next(s for s in src["cases"] if s["change_m"]==c["change_m"])
        w=c["shoulder_speed_witness"]
        i=w["interval"]
        a,b=[s["solution"]["q_rad"][1] for s in r["records"][i:i+2]]
        t,u=[k["t_s"] for k in src["knots"][i:i+2]]
        speed=abs(b-a)*1.875/(u-t)
        assert w["abs_rad_s"]==pytest.approx(speed)
        for pid,nm,rpm in [(m.IDS[0],18.,228.),(m.IDS[1],48.,48.)]:
            entry=c["comparisons"][pid]
            assert entry["speed_vs_rated_speed"]["demand_fraction"]==pytest.approx(speed/(rpm*math.tau/60))
            assert entry["peak_vs_rated_torque"]["demand_fraction"]==abs(c["shoulder_torque_witness"]["signed_nm"])/nm


def test_incomplete_or_exceeded_references():
    assert m.compare(3,None) is None and m.compare(None,3) is None
    assert m.compare(3,3)["at_or_below_reference"]
    assert not m.compare(3.01,3)["at_or_below_reference"]
