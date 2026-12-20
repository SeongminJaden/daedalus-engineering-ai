import json
import numpy as np

from projects.manipulator import embodiment_riser_branch_clearance as study


def test_analytic_separation_contact_overlap_and_point_distance():
    f=np.eye(4)
    a=study.box(f,[2.,1.,.5])
    assert study.point_distance(np.array([1.,0.,0.]),*a)==0.
    assert study.point_distance(np.array([1.,1.,0.]),*a)==.5
    for shift,status in [(2.1,"separated"),(2.,"contact_or_unresolved"),(1.9,"envelope_overlap")]:
        f[0,3]=shift
        assert study.box_projection_margin(*a,*study.box(f,[2.,1.,.5]))["status"]==status


def test_archive_roster_and_independent_witness_projection():
    root=study.feedback.runner.fixture.ROOT
    d=json.loads((root/"embodiment-riser-branch-clearance-v1.json").read_bytes())
    assert d["sample_count"]==768 and d["full_feedback_replay_equal"]
    assert len(d["pairs"])==10 and len(d["excluded_adjacent_pairs"])==5
    assert d["attachment_clearance"].startswith("unassessed") and d["environment_clearance"].startswith("unassessed")
    _,_,arm=next(t for t in study.feedback.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    signs=np.array([[x,y,z] for x in (-1.,1.) for y in (-1.,1.) for z in (-1.,1.)])
    for row in d["pairs"]:
        w=row["worst"]
        assert sum(row["status_counts"].values())==768
        assert w["time_s"]==w["tick"]/192
        fk=study.forward_kinematics(arm,w["q_rad"])
        ranges=[]
        for name in row["pair"]:
            c,r,h=study.box(fk.link_transforms[name],d["link_size_local_xyz_m"][name])
            v=((signs*h)@r.T+c)@w["axis_world"]
            ranges.append((v.min(),v.max()))
        (a,b),(c,e)=ranges
        np.testing.assert_allclose(max(c-b,a-e),w["projection_margin_m"],atol=1e-14,rtol=0.)
        assert w["guarded_projection_m"] < w["projection_margin_m"]
