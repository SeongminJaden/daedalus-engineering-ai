import json
import numpy as np
import pytest

from core.assembly import forward_kinematics
from core.assembly.statics import link_com_positions
from projects.manipulator import embodiment_tcp_contact_holding as study


def test_byte_regeneration_and_source_failure_preservation():
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for case in d["cases"].values():
        assert len(case["rows"])==24
        assert case["other_joint_ratings"] is None
        for row in case["rows"]:
            assert row["shoulder_within_rated"]
            if row["condition"]=="overload":
                assert not row["raw_task_pass"]
    assert d["dynamic_torque"] is None


def test_signed_holding_against_independent_potential_gradient():
    d=json.loads(study.ARCHIVE.read_text())
    source=study.passive.wall.source
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    for wall,case in d["cases"].items():
        arm=source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        q=np.array(d["q_rad"])
        row=max(case["rows"],key=lambda r:r["sampled_peak_force_n"])
        weight=np.array(d["gravity_m_s2"])
        reaction=-row["sampled_peak_force_n"]*np.array(d["normal_world"])
        def potential(coords):
            points=link_com_positions(arm,coords)
            tcp=forward_kinematics(arm,coords).tool_position()
            return (-sum(link.mass_kg(d["density_kg_m3"])*weight@points[link.name] for link in arm.links)
                    -(d["payload_kg"]*weight+reaction)@tcp)
        h=1e-6
        gradient=[(potential(q+h*e)-potential(q-h*e))/(2*h) for e in np.eye(len(q))]
        np.testing.assert_allclose(gradient,row["holding_at_peak_force_nm"],rtol=0,atol=2e-8)


def test_unloaded_endpoint_can_govern_and_invalid_force_is_rejected():
    d=json.loads(study.ARCHIVE.read_text())
    r=dict(d["cases"]["3.5"]["rows"][0],trace_sha256="control",cap_pass=True,sampled_peak_force_n=2.)
    result=study.screen(r,np.array([-3.]),np.array([1.]),0,d["catalog_entry"])
    assert result["governing_contact_force_n"]==[0.] and result["worst_abs_holding_nm"]==[3.]
    with pytest.raises(ValueError,match="compressive"):
        study.screen(dict(r,sampled_peak_force_n=-1.),np.zeros(1),np.ones(1),0,d["catalog_entry"])
