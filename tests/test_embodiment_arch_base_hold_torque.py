from collections import Counter
import json

import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from projects.manipulator import embodiment_arch_base_hold_torque as hold


def saved():
    fixed = hold.motion.path.prior.height.baseline.local.base.fixed
    return fixed, (fixed.bc.ROOT / "embodiment-arch-base-hold-torque-v1.json").read_bytes()


def test_exact_archive_full_roster_and_delta():
    _, raw = saved()
    d = hold.study()
    assert (json.dumps(d,indent=2,allow_nan=False)+"\n").encode() == raw
    assert Counter(s["kind"] for s in d["poses"].values()) == {"recorded":84,"interior":246}
    assert len(d["routes"]) == 8 and len(d["models"]) == 2
    assert {k for r in d["routes"] for k in r["ordered_pose_ids"]} == set(d["poses"])
    for s in d["poses"].values():
        assert s["candidate_nm"] == s["baseline_nm"] and s["candidate_minus_baseline_nm"] == [0.]*6


def test_holding_torque_independent_energy_gradient():
    fixed, raw = saved()
    d = json.loads(raw)
    src = fixed.load(*hold.motion.INTERIOR)
    for r in d["routes"][::2]:
        key = next(k for k in r["ordered_pose_ids"] if k in src["interiors"])
        q = np.array(src["interiors"][key]["q_rad"])
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), r["forearm_change_m"])
        arm.tool_offset_m += .02
        for h,label in ((.09,"baseline_nm"),(.1715625,"candidate_nm")):
            arm.link("base_column").genome.section.outer_height_m = h
            def potential(joints):
                fk = forward_kinematics(arm,joints)
                com = [fk.link_transforms[l.name] @ np.r_[l.com_local(),1.] for l in arm.links]
                return -sum(l.mass_kg(d["density_kg_m3"]) * gravity_vector() @ c[:3] for l,c in zip(arm.links,com,strict=True))
            eps = 1e-6
            gradient = [(potential(q+eps*axis)-potential(q-eps*axis))/(2*eps) for axis in np.eye(6)]
            np.testing.assert_allclose(gradient,d["poses"][key][label],rtol=0,atol=1e-8)
