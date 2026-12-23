from copy import deepcopy
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_pose_midwall as m


def archived():
    return json.loads((m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-midwall-v1.json").read_bytes())


def test_pinned_parent_rows_and_discrete_frontiers():
    report=archived()
    old=m.wall.payload.load(m.SOURCE,m.SHA)
    assert len(report["comparisons"])==4
    for group in report["comparisons"]:
        assert group["nondominated_gauges_mm"]==[3,3.5,4]
        a,b,c=group["candidates"]
        assert a["mass_kg"]<b["mass_kg"]<c["mass_kg"]
        assert a["objective_values"][0]<b["objective_values"][0]<c["objective_values"][0]
        for idx in [1,2]:
            assert a["objective_values"][idx]>b["objective_values"][idx]>c["objective_values"][idx]
        for x in (a,c):
            src=next(r for r in old["cases"] if x["design_sha256"]==r["design_sha256"])
            record=src["by_mass_kg"][str(group["payload_kg"])]
            assert x["trace_sha256"]==record["trace_sha256"]


def test_dominated_and_incomplete_controls():
    a,b,c=[deepcopy(archived()["new_designs"][0]) for _ in range(3)]
    a["wall_mm"],c["wall_mm"]=3,4
    b["by_mass_kg"]["0.0"]["peaks"]["shoulder_abs_nm"]["shoulder_abs_nm"]+=1
    c["by_mass_kg"]["0.0"]["count"]-=1
    report=m.comparison([a,b,c],0.)
    assert report["nondominated_gauges_mm"]==[3]
    assert [r["dominated_by_mm"] for r in report["candidates"]]==[[],[3],None]


def test_witnesses_replayed_with_own_inertia_and_section():
    src=m.wall.payload.load(m.wall.base.tracking.PARENT,m.wall.base.tracking.SHA)
    for c,route in zip(archived()["new_designs"],src["cases"],strict=True):
        arm=m.wall.section_arm(m.wall.design(c["change_m"],4),(50,70,3.5))
        assert m.wall.demo._digest(arm.model_dump(mode="json"))==c["design_sha256"]
        for mass,result in c["by_mass_kg"].items():
            for key,w in result["peaks"].items():
                i=w["interval"]
                x,y=[np.array(r["solution"]["q_rad"]) for r in route["records"][i:i+2]]
                dt=src["knots"][i+1]["t_s"]-src["knots"][i]["t_s"]
                q,v,a=m.wall.base.state(x,y,w["fraction"],dt)
                M,g,bias=m.wall.payload.point_terms(arm,q,v,float(mass),m.wall.payload.TCP)
                tau=m.wall.base.inverse_dynamics(arm,q,v,a,m.wall.base.DENSITY)+M@a+g+bias
                beam=m.wall.beam.response(arm,m.wall.beam.section(arm),(q,v,a),float(mass),tau,2)
                actual=abs(tau[1]) if key=="shoulder_abs_nm" else beam[key]
                assert actual==pytest.approx(w[key],rel=1e-12)
