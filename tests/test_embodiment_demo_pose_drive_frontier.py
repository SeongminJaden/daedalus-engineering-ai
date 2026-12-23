import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_pose_drive_frontier as m


def test_exact_regeneration_and_coordinate_maxima():
    d=m.study()
    path=m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-drive-frontier-v1.json"
    assert path.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    full=m.wall.payload.load(m.TRACE,m.SHA)
    for g in d["groups"]:
        for c in g["candidates"]:
            tr=next(t for t in full["cases"] if t["design_sha256"]==c["design_sha256"] and t["payload_kg"]==g["payload_kg"])
            assert c["shoulder_samples_sha256"]==tr["samples_sha256"]
            assert c["objective_values"][1:3]==[max(abs(s[k]) for s in tr["samples"]) for k in ("torque_nm","speed_rad_s")]
            assert c["torque_peak"]["time_s"]!=c["speed_peak"]["time_s"]


def test_crossed_design_schedule_trace_and_payload_are_rejected():
    full=m.wall.payload.load(m.TRACE,m.SHA)
    c=full["cases"][0]
    wall=m.wall.payload.load(m.frontier.mid.SOURCE,m.frontier.mid.SHA)
    structural=next(r for r in wall["cases"] if r["design_sha256"]==c["design_sha256"])
    for k,v in [("design_sha256","bad"),("source_joint_records_sha256","bad"),("parent_trace_sha256","bad"),
                ("samples_sha256","bad"),("payload_kg",.25)]:
        with pytest.raises(ValueError,match="identity mismatch"):
            m.join(dict(c,**{k:v}),structural)


def test_independent_pairwise_dominance():
    for g in m.study()["groups"]:
        rows=g["candidates"]
        values=np.array([r["objective_values"] for r in rows])
        delta=values[:,None,:]-values[None,:,:]
        dominates=(delta<=0).all(axis=2)&(delta<0).any(axis=2)
        assert not dominates.any()
        assert g["nondominated_designs"]==[r["design_sha256"] for r in rows]
        v=values[:,[0,1,3,4]]
        delta=v[:,None,:]-v[None,:,:]
        reduced=(delta<=0).all(axis=2)&(delta<0).any(axis=2)
        assert [r["change_m"] for i,r in enumerate(rows) if not reduced[:,i].any()]==[-.02]*3
