import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_seed_beam as m

DATA=m.seed.parent.prior.DATA
ARCHIVE=DATA/"embodiment-seed-beam-v1.json"


def test_regenerated_bytes_lineage_and_roster():
    d=m.study()
    assert ARCHIVE.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert all(hashlib.sha256((DATA/name).read_bytes()).hexdigest()==sha for name,sha in d["sources"].items())
    p=json.loads((DATA/m.SOURCE).read_bytes())
    assert len(d["rows"])==52
    assert {(r["seed_id"],r["target_id"]) for r in d["rows"]}=={(r["seed_id"],r["target_id"]) for r in p["rows"]}
    for r,o in zip(d["rows"],p["rows"],strict=True):
        assert r["load_row_sha256"]==m.seed.parent.prior._digest(o)
        assert r["q_sha256"]==o["q_sha256"] and r["status"]==o["status"]
        assert [s["payload_kg"] for s in r["loads"]]==list(m.seed.MASSES)


def test_incremental_point_load_against_analytic_cantilever():
    out=json.loads(ARCHIVE.read_bytes())
    source=json.loads((DATA/m.seed.PARENT).read_bytes())
    arm=m.seed.parent.prior.build_arm()
    props=out["section"]
    L=props["length_m"]
    area=.05*.07-(.05-.008)*(.07-.008)
    EI_y,EI_z=props["ei_y_nm2"],props["ei_z_nm2"]
    E=props["modulus_pa"]
    for r,p in zip(out["rows"],source["rows"],strict=True):
        if r["assessment"]!="assessed":
            continue
        fk=forward_kinematics(arm,p["holding"]["q_rad"])
        frame=fk.link_transforms["forearm"]
        tcp=frame[:3,:3].T@(fk.tool_position()-frame[:3,3])
        zero=r["loads"][0]["beam"]
        for load in r["loads"][1:]:
            force=frame[:3,:3].T@(load["payload_kg"]*gravity_vector())
            tip_moment=np.cross(tcp-[L,0.,0.],force)
            root=np.cross(tcp,force)
            expected=[force[0]/area-sy*root[2]*.035*E/EI_z+sz*root[1]*.025*E/EI_y for sy in (-1,1) for sz in (-1,1)]
            tip=[0.,(force[1]*L**3/3+tip_moment[2]*L**2/2)/EI_z,(force[2]*L**3/3-tip_moment[1]*L**2/2)/EI_y]
            b=load["beam"]
            np.testing.assert_allclose(np.subtract(b["corner_stress_pa"],zero["corner_stress_pa"]),expected,atol=1e-8)
            np.testing.assert_allclose(np.subtract(b["tip_local_m"],zero["tip_local_m"]),tip,atol=1e-16)
            assert b["elbow_projection_error_nm"]<1e-10


def test_refused_rows_unassessed_ranges_reproduce():
    d=json.loads(ARCHIVE.read_bytes())
    refused=[r for r in d["rows"] if r["status"]=="outside_reach_bound"]
    assert len(refused)==13 and all(s["beam"] is None for r in refused for s in r["loads"])
    for s in d["summaries"]:
        valid=[v["beam"] for r in d["rows"] if r["target_id"]==s["target_id"] for v in r["loads"]
               if v["payload_kg"]==s["payload_kg"] and v["beam"] is not None]
        assert len(valid)==s["assessed"]
        for k in m.METRICS:
            if valid:
                assert [x["value"] for x in s["extrema"][k]]==[min(x[k] for x in valid),max(x[k] for x in valid)]
            else:
                assert s["extrema"][k] is None
