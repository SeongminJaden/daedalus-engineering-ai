import json
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import mass_matrix
from projects.manipulator import embodiment_behavior_clone_wall_feedback as m


def test_same_kinematics_different_inertia():
    _,_,pair,_,arm,variant,_=m.inputs()
    for policy in pair["policies"].values():
        for knot in policy["knots"]:
            q=knot["q_rad"]
            np.testing.assert_array_equal(forward_kinematics(arm,q).tool,forward_kinematics(variant,q).tool)
    assert np.linalg.norm(mass_matrix(arm,q,2700.)-mass_matrix(variant,q,2700.))>1e-5
    assert variant.link("forearm").mass_kg(2700.)<arm.link("forearm").mass_kg(2700.)


def test_archived_comparison_and_gravity():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-wall-feedback-v1.json").read_text())
    m.fb.bc.verify(d)
    base,_,_,_,_,_,key=m.inputs()
    assert d["variant_sha256"]==key
    for i,comparison in enumerate(d["comparisons"]):
        for n,case in d["cases"].items():
            run=case["runs"][i]
            assert run["plant_dt_s"]==1/comparison["plant_hz"]
            assert comparison["three_minus_four_um"][n]==1e6*(run["endpoint_goal_error_m"]-base["short_runs"][n][i]["endpoint_goal_error_m"])
            if i==1:
                assert case["new_pose_gravity"]["final_q_rad"]==run["final_q_rad"]
    assert d["endpoint_refinement"]==m.short.ref.compare([(r["plant_hz"],r["new_endpoints_um"]) for r in d["comparisons"]])[0]
