import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from projects.manipulator import embodiment_behavior_clone_release_guarantee as model


def test_inclusive_guarantees_and_archived_upper_witnesses():
    j=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-release-guarantee-v1.json"
    assert j==json.loads(path.read_text())
    for name,expected,upper in (("2mm",.003333,.05),("3mm",.005192,.1)):
        r=j["cases"][name]
        assert r["certified_inclusive_per_joint_deg"]==expected and r["ambiguity_witness_per_joint_deg"]==upper
        budget=r["nominal_margin_nm"]-1e-12
        rate=r["projection_lipschitz_nm_per_rad"]
        assert budget-rate*math.radians(expected)>0
        assert budget-rate*math.radians(expected+.000001)<0
        assert r["witness_max_required_noise_nm"]<=j["per_reading_error_nm"]


def test_independent_torque_differences_under_adverse_directions():
    fb=model.uncertainty.angles.PAIR.envelope.fb
    exact=fb.dynamics.load(*model.uncertainty.SOURCE)
    access=model.uncertainty.angles.PAIR.envelope.access
    arm=access.loaded.model.source.matched.inputs()[-2]
    arms=[access.tare.beam.section_arm(arm,(50,70,w)) for w in (2,3)]
    density=access.loaded.model.source.DENSITY
    bound=model.joint_lipschitz(arms,density,exact["channels"],[.2,.3],.1)
    def difference(q):
        result=[]
        for a,m,c in zip(arms,(.2,.3),([.1,-.1,.1],[-.1,.1,-.1])):
            fk=forward_kinematics(a,q)
            point=fk.tool_position()+fk.tool[:3,:3]@c
            result.append(joint_torques(a,q,density)[1:3]-
                          [fk.joint_axes[n]@np.cross(point-fk.joint_origins[n],m*gravity_vector()) for n in exact["channels"]])
        return np.subtract(*result)
    rng=np.random.default_rng(710)
    for r in exact["actual"].values():
        for q in np.array(r["q_rad"]):
            jac=np.column_stack([(difference(q+1e-5*e)-difference(q-1e-5*e))/2e-5 for e in np.eye(len(q))])
            assert np.all(np.sum(abs(jac),axis=1)<=list(bound.values()))
            step=rng.choice([-1,1],size=len(q))*.002
            assert np.all(abs(difference(q+step)-difference(q))<=.002*np.array(list(bound.values())))
