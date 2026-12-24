import hashlib
import json
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_sequential_achieved_stock as study

ARCHIVE = study.REPLAY_PATH.with_name("embodiment-sequential-achieved-stock-v1.json")


def test_exact_regeneration_and_roster():
    result = study.audit()
    raw = (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert raw == ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="c1b4c2d935173abb6373981519fca05c1ad63422e3925b82f64ef837b3952806"
    assert len(result["states"])==9 and len(result["occurrences"])==12
    for key,s in result["states"].items():
        assert study.digest([s["design_sha256"],s["q_rad"]])==key
        assert len(s["pairs"])==15 and sum(p["adjacent"] for p in s["pairs"])==5


def test_failed_deadline_exact_distance_and_blocked_successor():
    data=json.loads(ARCHIVE.read_bytes())
    rows=[o for o in data["occurrences"] if o["design"]=="nominal" and
          o["route"]=="lateral_approach" and o["side"]=="terminal"]
    failed, blocked=rows
    assert failed["status"]=="fail" and failed["original_placement"]=="terminal_q_not_archived"
    assert failed["comparison"] is None and blocked["state_id"] is None
    assert blocked["status"]=="blocked_by_prior_waypoint"
    s=data["states"][failed["state_id"]]
    p=min((p for p in s["pairs"] if not p["adjacent"]),key=lambda p:p["distance_mm"])
    arm=study.stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    frames=forward_kinematics(arm,s["q_rad"]).link_transforms
    cad=study.stock.geometry.cad
    kernel=cad.require_kernel()
    bodies=[]
    for n in p["pair"]:
        link=arm.link(n)
        section=link.genome.section
        body=cad.build_solid(link.length_m,section.outer_width_m,section.outer_height_m,
                             section.wall_thickness_m,kernel,link_frame=True)
        bodies.append(cad._place(body,frames[n],kernel))
    assert bodies[0].distance_to(bodies[1])==pytest.approx(3.45402861,abs=1e-8)
    assert p["distance_mm"]==pytest.approx(3.45402861,abs=1e-8)
