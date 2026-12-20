import json

import numpy as np

from projects.manipulator import embodiment_riser_peak_gravity as model


def test_difference_is_signed_and_distinct_from_difference_in_norms():
    a={key:[0.,2.,0.] for key in model.VECTORS}
    b={key:[2.,0.,0.] for key in model.VECTORS}
    delta=model.difference(a,b)
    assert delta["total_root_force_n"]==[-2.,2.,0.]
    assert np.linalg.norm(delta["tool_displacement_m"])>0
    assert np.linalg.norm(a["tool_displacement_m"])-np.linalg.norm(b["tool_displacement_m"])==0


def test_archive_peak_and_counterfactual_wrench_independent_static_control():
    d=json.loads((model.ref.ROOT/"embodiment-riser-peak-gravity-v1.json").read_bytes())
    parent=model.ref.frozen(model.PARENT,model.PARENT_SHA)
    state=d["state"]
    assert d["full_replay_equal"] and d["replayed_samples"]==960
    assert state["tick"]==parent["peak"]["tick"] and state["time_s"]==parent["peak"]["time_s"]
    assert d["moving"]["tool_displacement_m"]==parent["peak"]["tool_vector_local_m"]
    for name in model.VECTORS:
        np.testing.assert_allclose(np.add(d["stationary_gravity"][name],d["motion_dependent"][name]),d["moving"][name],rtol=0,atol=1e-14)
    assert d["moving_minus_stationary_norm_m"]==d["moving"]["norm_m"]-d["stationary_gravity"]["norm_m"]
    _,_,arm=next(t for t in model.slower.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    physical=model.beam.section_arm(arm,(80,100,5.94))
    from core.assembly import forward_kinematics
    from projects.manipulator.embodiment_fixture_wrench import DENSITY
    from projects.manipulator.embodiment_fixture_distributed import gravity_vector
    fk=forward_kinematics(physical,np.array(state["q_rad"]))
    rot=fk.link_transforms["forearm"][:3,:3]
    names=[j.child for j in physical.ordered_joints()]
    total_mass=sum(physical.link(name).mass_kg(DENSITY) for name in names[names.index("forearm"):])+d["physical_payload_kg"]
    np.testing.assert_allclose(d["stationary_gravity"]["total_root_force_n"],total_mass*(rot.T@gravity_vector()),atol=1e-12)
