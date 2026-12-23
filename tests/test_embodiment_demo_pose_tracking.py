import json
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_demo_pose_tracking as M


@pytest.fixture(scope="module")
def report():
    return M.study()


def test_byte_reproduction_nesting_and_interior_peaks(report):
    path=M.parent.source.DATA/"embodiment-demo-pose-tracking-v1.json"
    assert path.read_bytes()==(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    for c in report["cases"]:
        for s in c["intervals"]:
            assert [g["points"] for g in s["grids"]]==[17,65,257]
            for k in ("position_m","orientation_rad"):
                p=[g["peaks"][k] for g in s["grids"]]
                assert all(0<r["fraction"]<1 for r in p)
                assert all(b["increase_from_previous"]==b["value"]-a["value"]>=0 for a,b in zip(p,p[1:]))


def test_independent_pose_at_finest_witness(report):
    src=json.loads((M.parent.source.DATA/M.PARENT).read_bytes())
    case=src["cases"][0]
    arm=M.parent.source.demo._changed_forearm_length(M.parent.source.demo.build_arm(),case["change_m"])
    a,b=[np.array(r["solution"]["q_rad"]) for r in case["records"][:2]]
    left,right=src["knots"][:2]
    for name,w in report["cases"][0]["intervals"][0]["grids"][-1]["peaks"].items():
        t=w["fraction"]
        tcp=forward_kinematics(arm,a+(b-a)*(6*t**5-15*t**4+10*t**3)).tool
        if name=="position_m":
            expected=np.linalg.norm(tcp[:3,3]-np.average([left["xyz_m"],right["xyz_m"]],weights=[1-t,t],axis=0))
        else:
            ref=Rotation.from_euler("x",.03*t)
            expected=(ref.inv()*Rotation.from_matrix(tcp[:3,:3])).magnitude()
        assert w["value"]==pytest.approx(expected,abs=1e-14)
        assert w["time_s"]==pytest.approx(.35*t)


def test_failed_interval_preserved_without_sampling():
    records=[dict(knot=i,status=status,target_sha256=str(i)) for i,status in enumerate(["ik_failed","blocked_after_failed_knot"])]
    assert M.interval(None,({},{}),records)["grids"] is None
