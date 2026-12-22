import json
from projects.manipulator import embodiment_development_feedback_geometry as model


def test_dense_trace_matches_every_control_tick_and_extremum():
    prior=model.paired.prior.prior
    data=json.loads((prior.model.DATA/"embodiment-development-feedback-geometry-v1.json").read_text())
    source=prior.geom.task.postures.prior.load(*model.SOURCE)
    assert data.pop("content_sha256")==prior.model._digest(data)
    for c,old in zip(data["cases"],source["cases"],strict=True):
        arm=model.paired.prior.replay.screen.section_arm(prior.model._changed_forearm_length(prior.model.build_arm(),-.02),(50,70,c["wall_mm"]))
        states=c["states"]
        assert [s["index"] for s in states]==list(range(541))
        assert c["states_sha256"]==prior.model._digest(states)
        run,=[r for r in old["runs"] if r["plant_hz"]==400]
        for s,r in zip(states[::20],run["rows"],strict=True):
            assert s["q_rad"]==r["q_rad"] and s["v_rad_s"]==r["v_rad_s"]
        for channel,worst in c["minimum"].items():
            witnesses=[r for r in model.checks(arm,states[worst["index"]]["q_rad"]) if r["channel"]==channel]
            assert min(r["margin_m"] for r in witnesses)==worst["margin_m"]
            assert worst["passes"] and worst["margin_m"]>0
        assert c["failures"]==[] and c["check_count"]==541*25
