import json
import numpy as np
from projects.manipulator import embodiment_fixture_section_tracking as s


def test_separate_plant_inertia_and_unchanged_nominal_kinematics():
    arm,_,_=s.ref.inputs(s.CELL[1],s.CELL[0])
    heavy=s.section_arm(arm,s.SECTIONS[-1])
    q=np.array([.1,-.4,.6,.3,-.2,.05])
    v=np.linspace(.1,.6,6)
    com=[.04,.02,0.]
    mr,br=s.terms(arm,q,v,.55,com)
    mh,bh=s.terms(heavy,q,v,.55,com)
    assert np.array_equal(s.ref.forward_kinematics(arm,q).tool,s.ref.forward_kinematics(heavy,q).tool)
    assert not np.allclose(mr,mh) and not np.allclose(br,bh)
    assert np.array_equal(mr,s.terms(arm,q,v,.55,com)[0])


def test_baseline_archive_and_same_design_controller_on_heavier_plant():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-tracking-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-blend-matrix-v1.json",s.MATRIX_SHA)
    control,=(c["blended"] for c in old["cases"] if (c["task_id"],c["role"],c["velocity_phase"])==s.CELL)
    reference,heavy=d["cases"]
    assert all(control[k]==v for k,v in reference.items() if k!="width_height_wall_mm")
    assert reference["width_height_wall_mm"]==d["controller_section_mm"]!=heavy["width_height_wall_mm"]
    assert heavy["fit"] is None and heavy["at_4s"] is None
    assert heavy["status"]=="sampled_joint_travel_violation"
    assert heavy["transfer_position_rms_m"]!=reference["transfer_position_rms_m"]
    for row in d["cases"]:
        assert len(row["clip_counts"])==len(row["peak_requested_nm"])==6
        assert all((c>0)==(p>10.) for c,p in zip(row["clip_counts"],row["peak_requested_nm"]))
