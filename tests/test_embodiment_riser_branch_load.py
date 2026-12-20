import json
import numpy as np
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_riser_branch_load as model


def test_segment_ends_carry_both_accelerations():
    spline=CubicHermiteSpline([0.,1.,2.],[[0.],[1.],[3.]],[[0.],[0.],[0.]])
    rows=model.states(spline,2)
    l,r=rows[2:4]
    assert l["reference_index"]==r["reference_index"]==2 and l["time_s"]==r["time_s"]==1.
    assert l["q_rad"]==r["q_rad"] and l["velocity_rad_s"]==r["velocity_rad_s"]
    assert l["acceleration_rad_s2"]==[-6.] and r["acceleration_rad_s2"]==[12.]


def test_archived_vector_sum_caps_and_one_sided_loads():
    root=model.prior.ep.peak.ref
    d=json.loads((root.ROOT/"embodiment-riser-branch-load-v1.json").read_bytes())
    parent=root.frozen(model.PARENT,model.PARENT_SHA)
    assert len(d["samples"])==d["torque"]["sites"]==396
    assert len(d["torque"]["internal_knots"])==11
    assert max(r["inertia_residual_nm"] for r in d["torque"]["internal_knots"])<1e-10
    for row in d["samples"]:
        expected=parent["samples"][row["reference_index"]]
        assert abs(row["rigid_fk_error_m"]-expected["position_error_m"])<1e-13
        vec=np.array(row["rigid_residual_base_m"])+row["deformation_base_m"]
        assert abs(np.linalg.norm(vec)-row["one_way_loaded_error_m"])<1e-15
    assert d["checks"]["sampled_output_torque"]==all(j["margin_nm"]>=0 for j in d["torque"]["joint_peaks"])
    assert d["checks"]["sampled_deformation"]==all(r["deformation_m"]<=1e-6 for r in d["samples"])
