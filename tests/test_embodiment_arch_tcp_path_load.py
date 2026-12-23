import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from core.materials import get_material

from projects.manipulator import embodiment_arch_tcp_path_load as study


def saved():
    return json.loads((study.budget.base.fixed.bc.ROOT / "embodiment-arch-tcp-path-load-v1.json").read_text())


def test_roster_pose_lineage_and_peaks():
    report = saved()
    src = study.budget.base.fixed.load(*study.PATH)
    expected = {(r["pair_id"], r["site"], w, m) for r in src["rows"] for w in (2,3,4) for m in study.budget.MODES}
    source = {(r["pair_id"], r["site"]): r for r in src["rows"]}
    for row in report["rows"]:
        key = row["pair_id"], row["site"]
        expected.remove((*key, row["wall_mm"], row["mode"]))
        r = source[key]
        trial = r["cases"][1]["results"][row["mode"]]
        assert row["local_goal_pass"] == trial["passed"]
        q = [r["seed_rad"]] + [s["q_after_rad"] for s in trial["updates"]]
        assert [s["q_sha256"] for s in row["samples"]] == [study.budget.base.fixed.bc._digest(x) for x in q]
        for name, peak in row["peaks"].items():
            assert peak["value"] == row["samples"][peak["update"]][name] == max(s[name] for s in row["samples"])
    assert not expected


def test_local_bending_check_and_changed_tcp_rejection():
    bc = study.budget.base.fixed.bc
    arm = bc.build_arm()
    arm.tool_offset_m += .02
    q = bc.SEED
    pose = forward_kinematics(arm, q)
    root = pose.link_transforms["forearm"]
    link = arm.link("forearm")
    moment = root[:3,2]
    result = study.demand(arm, q, moment, pose.tool_position().tolist())
    props = link.genome.section_properties()
    curvature = 1 / (get_material(link.genome.material_id).youngs_modulus_pa * props.i_x_m4)
    offset = pose.tool_position() - (root[:3,3] + root[:3,0]*link.length_m)
    expected = curvature*(link.length_m**2/2*root[:3,1] + link.length_m*np.cross(moment, offset))
    np.testing.assert_allclose(result["displacement_base_m"], expected, atol=1e-17)
    with pytest.raises(ValueError, match="archived achieved"):
        study.demand(arm, q, moment, [0,0,0])
