import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, position_jacobian
from core.assembly.statics import gravity_vector, link_com_positions
from physics.dynamics.equations import mass_matrix
from projects.manipulator import embodiment_tcp_contact_motion as motion


def test_reproduction_and_shared_motion():
    d=motion.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==motion.ARCHIVE.read_bytes()
    a,b=d["cases"].values()
    for ar,br in zip(a["samples"],b["samples"],strict=True):
        for k in ("q_rad","qd_rad_s","qdd_rad_s2","tcp_m","external_force_n"):
            assert ar[k]==br[k]
        assert ar["joint_limits_pass"] and br["joint_limits_pass"]
    assert a["shoulder_peak_nm"]!=b["shoulder_peak_nm"]


def test_independent_total_energy_rate_at_nonstationary_samples():
    d=json.loads(motion.ARCHIVE.read_text())
    source=motion.holding.passive.wall.source
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    parent=json.loads(motion.holding.ARCHIVE.read_text())
    for wall,c in d["cases"].items():
        arm=source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        initial=np.array(c["samples"][0]["q_rad"])
        shoulder=c["shoulder_index"]
        def energy(t):
            q,v,_=motion.command(initial,shoulder,t)
            pose=forward_kinematics(arm,q)
            coms=link_com_positions(arm,q)
            tcp=pose.tool_position()
            tcp_v=position_jacobian(arm,q)@v
            penetration=max(0.,np.dot(tcp-c["samples"][0]["tcp_m"],d["normal_world"]))
            rho=parent["density_kg_m3"]
            return (.5*v@mass_matrix(arm,q,rho)@v+.5*d["payload_kg"]*tcp_v@tcp_v
                    +.5*d["rotor_inertia_kg_m2"]*v[shoulder]**2+.5*d["stiffness_n_m"]*penetration**2
                    -sum(link.mass_kg(rho)*gravity_vector()@coms[link.name] for link in arm.links)
                    -d["payload_kg"]*gravity_vector()@tcp)
        for i in (3,8,13):
            r=c["samples"][i];t=r["time_s"];h=1e-6
            assert np.dot(r["total_required_nm"],r["qd_rad_s"])==pytest.approx((energy(t+h)-energy(t-h))/(2*h),abs=2e-8)


def test_quintic_end_conditions_and_peak_witnesses():
    d=json.loads(motion.ARCHIVE.read_text())
    for c in d["cases"].values():
        rows=c["samples"]
        for r in (rows[0],rows[-1]):
            assert np.all(np.array(r["qd_rad_s"])==0) and np.all(np.array(r["qdd_rad_s2"])==0)
        peaks=np.max(np.abs([r["total_required_nm"] for r in rows]),axis=0)
        np.testing.assert_array_equal(peaks,c["peak_abs_joint_nm"])
        assert c["shoulder_peak_nm"]==abs(rows[c["shoulder_peak_index"]]["total_required_nm"][c["shoulder_index"]])
