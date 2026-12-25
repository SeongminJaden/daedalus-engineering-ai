import pytest
from drivetrain import sourced
from projects.manipulator import embodiment_lateral_shoulder_sizing as study


@pytest.fixture(scope="module")
def report():
    return study.audit(1.30)


def test_all_cases_pairwise_scalar_and_inertia_checks(report):
    assert [r["wall_mm"] for r in report["cases"]]==[3.4,3.5,3.6,3.9,4.,4.1]
    for case in report["cases"]:
        samples=case["samples"]
        assert len(samples)==32 and {s["tick"] for s in samples}==set(range(17))
        for pid,est in case["parts"].items():
            motor=sourced.sourced_motor(pid)
            inertia=motor.rotor_inertia_kg_m2*motor.gear_ratio**2
            assert report["parts"][pid]["ideal_output_rotor_inertia_kg_m2"]==inertia
            out=[abs(s["load_nm"]+inertia*s["acceleration_rad_s2"]) for s in samples]
            assert abs(est["torque_witness"]["estimated_output_nm"])==max(out)
            assert est["checks"]["torque"]==(max(out)<=motor.nominal_torque_nm)
            assert est["checks"]["speed"]==(max(abs(s["speed_rad_s"]) for s in samples)<=motor.nominal_speed_rad_s)
            assert est["checks"]["mass"]==(est["combined_forearm_and_drive_kg"]<=1.30)
            assert est["thermal_duty"] is est["installed_closed_loop"] is est["installed_torque_speed_envelope"] is None


def test_signed_inertia_and_missing_limits():
    p=next(iter(study.references().values()))
    s=[dict(tick=0,side="outgoing",load_nm=2.,acceleration_rad_s2=-1.,speed_rad_s=0.)]
    result=study.fit_motion(s,p,.3,None)
    assert result["status"]=="unknown" and result["torque_witness"]["estimated_output_nm"]<2.
    assert study.fit_motion(s,dict(p,nominal_speed_rad_s=None),.3,2.)["checks"]["speed"] is None
    assert study.fit_motion(s,p,.3,.5)["status"]=="exceeds_scalar"


def test_no_replay_for_altered_reference():
    with pytest.raises(ValueError,match="schedule"):
        study.reconstruct(None,dict(reference_q_rad=[0.]*6),dict(retarget_q_rad=[0.]*6),
                          [0.]*3,dict(references_sha256="changed"),{})
