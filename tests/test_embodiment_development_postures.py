import json
from projects.manipulator import embodiment_development_postures as model


def test_endpoint_selection_control_and_timed_replay():
    path=model.prior.aligned.DATA/"embodiment-development-postures-v1.json"
    data=json.loads(path.read_text())
    assert data.pop("content_sha256")==model.prior.aligned._digest(data)
    for case in data["cases"]:
        arm=model.prior.aligned._changed_forearm_length(model.prior.aligned.build_arm(),case["forearm_change_m"])
        assert len({r["candidate_sha256"] for r in case["candidates"]})==len(model.SEEDS)
        for r in case["candidates"]:
            assert r==json.loads(json.dumps(model.screen(arm,data["target_base_m"],r["seed_rad"])))
        original=next(r for r in case["candidates"] if r["candidate_sha256"]==case["original_candidate_sha256"])
        assert original["ik"]["success"] and not original["qualifies"]
        eligible=[r for r in case["candidates"] if r["qualifies"]]
        if not eligible:
            assert case["selected"] is None
            continue
        chosen=case["selected"]
        best=max(eligible,key=lambda r:r["endpoint"]["worst"]["ground_m"]["margin"])
        assert best["candidate_sha256"]==chosen["candidate_sha256"]
        assert chosen["peak_speed_rad_s"]<=1 and chosen["peak_acceleration_rad_s2"]<=8
        assert chosen["approach"]["passes_primary"]
        assert chosen["approach"]["worst"]["ground_m"]["margin"]>0
        assert chosen["approach"]["worst"]["self_pedestal_m"]["margin"]>0
        assert chosen["approach"]["end_q_rad"]==best["ik"]["retarget_q_rad"]
        assert chosen["approach"]["start_q_rad"]==list(model.prior.aligned.SEED)
