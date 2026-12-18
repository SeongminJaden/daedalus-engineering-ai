import json
import numpy as np
import pytest

from core.materials import get_material
from projects.manipulator import embodiment_fixture_tracked_load as s
from projects.manipulator.embodiment_fixture_wrench import wrench


def test_stationary_control_and_wrong_torque():
    _,_,arm=next(iter(s.frozen_arms()))
    q=np.linspace(.2,-.1,arm.dof)
    v=np.zeros_like(q)
    com=[.04,.02,0.]
    link=arm.link("forearm")
    props=link.genome.section_properties()
    e=get_material(link.genome.material_id).axial_modulus_pa()
    beam=(link.length_m,e*props.i_y_m4,e*props.i_x_m4)
    static=wrench(arm,q,v,v,.55,com)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    tau=v.copy()
    tau[elbow]=static["projected_elbow_output_nm"]
    r=s.structural(arm,beam,elbow,q,v,v,tau,.55,com)
    signed=s.corners(link,np.array(static["gravity_force_n"]),np.array(static["gravity_moment_nm"]))
    assert abs(r["signed_root_normal_pa"])==pytest.approx(max(map(abs,signed.values())))
    tau[elbow]+=.02
    with pytest.raises(ValueError):
        s.structural(arm,beam,elbow,q,v,v,tau,.55,com)


def test_captured_states_hold_torque_and_reproduce_extrema():
    d=json.loads((s.ROOT/"embodiment-fixture-tracked-load-v1.json").read_bytes())
    states=d["states"]
    assert [r["tick"] for r in states]==list(range(768))
    assert all(a["applied_nm"]==b["applied_nm"] for a,b in zip(states[::2],states[1::2]))
    for period,rows in (("transfer",states[:384]),("hold",states[384:])):
        peak=d["peak_by_period"][period]
        assert peak["absolute_root_normal_pa"]["value"]==max(abs(r["signed_root_normal_pa"]) for r in rows)
        assert peak["tool_bend_m"]["value"]==max(r["tool_bend_m"] for r in rows)
    assert d["archive_replay_exact"]
