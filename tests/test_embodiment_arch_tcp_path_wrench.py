import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_tcp_path_wrench as study


def test_offset_wrench_equivalent_at_tcp_and_direct_root_balance():
    bc = study.prior.budget.base.fixed.bc
    arm = bc.build_arm()
    arm.tool_offset_m += .02
    pose = forward_kinematics(arm, bc.SEED)
    w = dict(frame="tool", force_n=[0,-1,0], free_couple_nm=[.05,0,0], offset_from_tcp_m=[0,0,.02])
    result = study.response(arm, pose, w)
    equivalent = study.response(arm, pose, dict(w, offset_from_tcp_m=[0,0,0],free_couple_nm=[.07,0,0]))
    for key in result:
        np.testing.assert_allclose(result[key], equivalent[key], rtol=1e-12, atol=1e-15)
    root = pose.link_transforms["forearm"]
    application = pose.tool_position() + pose.tool[:3,:3] @ w["offset_from_tcp_m"]
    force = pose.tool[:3,:3] @ w["force_n"]
    moment = np.cross(application-root[:3,3], force) + pose.tool[:3,:3] @ w["free_couple_nm"]
    np.testing.assert_allclose(root[:3,:3] @ result["root_moment_local_nm"], moment, atol=1e-15)
    with pytest.raises(ValueError):
        study.response(arm, pose, dict(w,frame="base"))


def test_all_archived_states_and_worst_wall_order():
    fixed = study.prior.budget.base.fixed
    parent = fixed.load(*study.PARENT)
    report = json.loads((fixed.bc.ROOT / "embodiment-arch-tcp-path-wrench-v1.json").read_text())
    assert len(report["rows"]) == len(parent["rows"]) == 96
    for row, old in zip(report["rows"],parent["rows"],strict=True):
        for key in old.keys() - {"peaks","samples"}:
            assert row[key] == old[key]
        assert [s["q_sha256"] for s in row["samples"]] == [s["q_sha256"] for s in old["samples"]]
        for metric, peak in row["peaks"].items():
            assert peak["value"] == row["samples"][peak["update"]][metric] == max(s[metric] for s in row["samples"])
    for mode in study.prior.budget.MODES:
        for metric in ("peak_von_mises_pa","tcp_displacement_m"):
            maxima = [max(r["peaks"][metric]["value"] for r in report["rows"] if r["mode"]==mode and r["wall_mm"]==w)
                      for w in (2,3,4)]
            assert maxima[0] > maxima[1] > maxima[2]


def test_reconstruct_one_archived_state_per_wall():
    fixed = study.prior.budget.base.fixed
    trace = fixed.load(*study.prior.PATH)["rows"][0]
    report = json.loads((fixed.bc.ROOT / "embodiment-arch-tcp-path-wrench-v1.json").read_text())
    case, = (c for c in trace["cases"] if c["cap_rad"] == .20)
    q = case["results"]["fresh_inference"]["updates"][-1]["q_after_rad"]
    for row in report["rows"][:6]:
        if row["mode"] != "fresh_inference":
            continue
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), trace["forearm_change_m"])
        arm.tool_offset_m += .02
        variant = study.prior.wall.section_arm(arm, (50,70,row["wall_mm"]))
        result = study.response(variant, forward_kinematics(variant,q), report["wrench"])
        assert row["samples"][-1] == dict(q_sha256=fixed.bc._digest(q), **result)
