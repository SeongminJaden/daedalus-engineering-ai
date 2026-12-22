import json
from projects.manipulator import embodiment_development_retarget_braking as study


def test_frozen_pairs_and_rank_reversal():
    report = study.study()
    assert report == json.loads((study.model.DATA/"embodiment-development-retarget-braking-v1.json").read_text())
    short, middle, long = [c["forearm_length_m"] for c in report["cases"]]
    peak = report["ranks"]["peak_error_m"]
    assert peak["baseline"]["ordered_tie_groups_m"] == [[short], [middle], [long]]
    assert peak["stopping_distance"]["ordered_tie_groups_m"] == [[long], [middle], [short]]
    assert [k for k,v in report["ranks"].items() if v["changed"]] == ["peak_error_m"]
    for case in report["cases"]:
        for key in ("baseline", "stopping_distance"):
            run = case[key]
            assert len(run["rows"]) == run["summary"]["within_tolerance_ticks"] == 28
            assert run["trajectory_sha256"] == study.model._digest(run["rows"])
            assert all(r["interval_joint_limits_pass"] and r["torque_passes"] for r in run["rows"])
            assert all(max(map(abs, r["qd_rad_s"])) <= 1+1e-12 for r in run["rows"])
            assert all(max(map(abs, r["interval_qdd_rad_s2"])) <= 8+1e-12 for r in run["rows"][1:])
        assert case["stopping_distance"]["summary"]["terminal_error_m"] > case["baseline"]["summary"]["terminal_error_m"]


def test_ranking_preserves_tied_and_incomplete_designs():
    def case(length, n):
        return dict(forearm_length_m=length, baseline=dict(summary=dict(completed=n==28, sampled_ticks=n, peak_error_m=.001)))
    ranked = study.ranking([case(.1, 28), case(.2, 28), case(.3, 5)], "baseline", "peak_error_m")
    assert ranked == dict(ordered_tie_groups_m=[[.1,.2]], incomplete_m=[.3])
