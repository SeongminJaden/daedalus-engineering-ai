import json
import math

from projects.manipulator import embodiment_arch_feedback_tcp as study


def test_arch_reproduction_and_feedback_lineage():
    archive = json.loads((study.fixed.bc.ROOT / "embodiment-arch-feedback-tcp-v1.json").read_text())
    assert study.study() == archive
    assert len(archive["rows"]) == 4
    for row in archive["rows"]:
        assert row["task"]["split"] == "held_out"
        for label, case in row["cases"].items():
            q = archive["seed_rad"]
            prev = None
            for goal, site in zip(row["task"]["xyz_m"], case["sites"], strict=True):
                assert site["increment"]["q_before_rad"] == q
                assert site["request"]["goal_xyz"] == goal
                assert site["response"] == study.fixed.clone.infer(site["request"])
                assert site["increment"]["action_m"] == site["response"]["tool_delta_xyz_m"]
                assert math.isclose(math.dist(site["actual_before_m"], site["request"]["tool_xyz"]),
                                    .020 if label == "stale" else 0., abs_tol=1e-12)
                if prev is not None:
                    assert site["actual_before_m"] == prev
                q, prev = site["increment"]["q_after_rad"], site["actual_after_m"]
            assert case["passes"] == 0


def test_parent_actions_do_not_enter_new_inference(monkeypatch):
    original = study.fixed.load

    def corrupt_parent_actions(name, digest):
        src = original(name, digest)
        if name == study.PARENT[0]:
            for row in src["rows"]:
                for site in row["sites"]:
                    del site["command"], site["request"]
        return src

    expected = study.study()
    monkeypatch.setattr(study.fixed, "load", corrupt_parent_actions)
    assert study.study() == expected
