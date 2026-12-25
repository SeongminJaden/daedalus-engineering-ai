import json

import numpy as np

from projects.manipulator import embodiment_connector_payload as study


def test_loaded_mass_inverse_consistency():
    arm = study.source.radial.bc.build_arm()
    joint, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    q,v,a = (np.linspace(lo,hi,6) for lo,hi in ((-.2,.3),(-.1,.1),(.4,-.3)))
    inertia = .2312192
    applied = study.controller.compensate(study.loaded.payload.torque(arm,q,v,a,.15),a,joint,inertia)
    np.testing.assert_allclose(study.plant(joint,inertia,.15)(arm,q,v,applied,2700.),a,atol=1e-10)
    assert max(abs(study.plant(joint,inertia,.125)(arm,q,v,applied,2700.)-a))>1e-3


def test_original_mass_exact_outer_tab_parity():
    parent = study.source.radial.previous.pinned(study.parent.ARCHIVE,study.SHA)
    part = study.parent.panel.choice.AK10
    c = parent["cases"][part]
    cmd = c["sites"]["outer_tab"]["modes"]["supervisor"]
    original = c["executions"][cmd["execution_sha256"]]
    donor = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm = study.source.transfer.wall.section_arm(donor,(40,80,3.5))
    measure = study.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    inertia = study.edge.prior.transfer.prior.sizing.references()[part]["ideal_output_rotor_inertia_kg_m2"]
    replay = study.replay(arm,measure,c["start"],cmd["ik"]["retarget_q_rad"],parent["goals_m"]["outer_tab"],
                          parent["limits"],inertia,inertia,.125)
    assert replay==original


def test_canonical_regeneration_and_paired_checks():
    r = study.audit()
    assert (json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for c in r["cases"].values():
        assert c["required"]==3 and c["commissioning_with_150g"] is None
        for row in c["sites"].values():
            old,new = row["original"],row["loaded"]
            assert row["reference_sha256"]==study.source.digest([s["reference_q_rad"] for s in row["run"]["trace"]])
            assert new["tracking_margin_m"]==r["limits"]["goal_limit_m"]-new["terminal_error_m"]
            assert new["stress_pa"]!=old["stress_pa"] and new["peak_requested_nm"]!=old["peak_requested_nm"]
            assert new["passed"] == all(new["checks"].values())
