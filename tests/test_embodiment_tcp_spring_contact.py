import json
import math
import numpy as np
import pytest

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_tcp_spring_contact as study


def test_force_sign_no_adhesion_and_conservation():
    result = study.impact(.5,.05,1000.,2.)
    for r in result["samples"]:
        assert r["depth_m"] >= 0 and r["reaction_n"] == -1000*r["depth_m"]
        assert r["kinetic_energy_j"]+r["spring_energy_j"] == pytest.approx(result["incident_energy_j"])
    start,end = result["samples"][0],result["samples"][-1]
    assert start["reaction_n"] == end["reaction_n"] == 0
    assert start["normal_speed_m_s"] == -end["normal_speed_m_s"]
    assert result["samples"][8]["spring_energy_j"] == pytest.approx(result["incident_energy_j"])


def test_gate_boundary_failure_and_stationary_controls():
    at_limit = study.impact(1.,.05,400.,1.)
    assert at_limit["force_pass"] and at_limit["peak_force_n"]==1.
    fail = study.impact(1.,.1,400.,1.)
    assert not fail["force_pass"]
    assert 2*math.sin(20*fail["threshold_reached_s"]) == pytest.approx(1.)
    idle = study.impact(1.,0.,400.,1.)
    assert idle["peak_force_n"]==0 and idle["separation_s"] is None
    for bad in (-1.,float("nan")):
        with pytest.raises(ValueError):
            study.impact(1.,bad,400.,1.)


def test_archive_and_independent_virtual_work_at_prescribed_posture():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    q = np.array(report["q_rad"])
    donor = study.wall.source.radial.bc._changed_forearm_length(study.wall.source.radial.bc.build_arm(),-.02)
    for gauge,c in report["cases"].items():
        arm = study.wall.source.transfer.wall.section_arm(donor,(40,80,float(gauge)))
        v = np.array(c["initial_qd_rad_s"])
        h = 1e-6
        offset = forward_kinematics(arm,q+h*v).tool_position()-forward_kinematics(arm,q-h*v).tool_position()
        speed = np.dot(offset,report["world_inward_unit_normal"])/(2*h)
        assert speed == pytest.approx(.03,abs=1e-9)
        assert np.dot(c["peak_external_joint_torque_nm"],v) == pytest.approx(-c["impact"]["peak_force_n"]*speed,abs=1e-9)
        assert .5*v @ np.array(c["mass_matrix_kg_m2"]) @ v == pytest.approx(c["impact"]["incident_energy_j"])
