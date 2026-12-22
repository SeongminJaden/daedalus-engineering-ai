import json
from projects.manipulator import embodiment_development_posture_task as model


def test_frozen_replay_control_handoff_and_limits():
    path=model.model.DATA/"embodiment-development-posture-task-v1.json"
    archive=json.loads(path.read_text())
    assert archive.pop("content_sha256")==model.model._digest(archive)==model.study()["content_sha256"]
    original=model.postures.prior.load(*model.postures.prior.SOURCE)
    for case,baseline in zip(archive["cases"],original["cases"],strict=True):
        assert case["selected_approach_passes"] and not case["original_approach_passes"]
        assert case["original_endpoint_ground_margin_m"]<0 and case["original_task"]["full_sampled_path_passes"]
        assert case["handoff_q_max_difference_rad"]==case["handoff_qd_max_difference_rad_s"]==0
        assert len(case["rollout"])==len(case["dynamics"])==28
        for row,ref,dyn in zip(case["rollout"],baseline["rollout"],case["dynamics"],strict=True):
            assert row["pair_id"]==ref["pair_id"] and row["run_id"]!=ref["run_id"]
            assert row["goal_error_m"]<=.005 and row["interval_joint_limits_pass"] and row["torque_passes"]
            assert max(map(abs,row["qd_rad_s"]))<=1+1e-12
            assert max(map(abs,row["interval_qdd_rad_s2"] or [0]))<=8+1e-12
            assert dyn["source_row_id"]==row["row_id"]
            assert dyn["dynamic_passes"] is (None if row["step"] in (0,27) else True)
