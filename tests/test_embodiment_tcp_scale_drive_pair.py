from projects.manipulator import embodiment_tcp_scale_drive_pair as study


def test_search_restrictions_missing_and_failed_gates():
    def entry(passed,mass):
        checks=dict.fromkeys(study.GATES,True)
        checks["tracking"]=passed
        return dict(mass_kg=mass,summary=dict(status="passed" if passed else "failed",checks=checks,peak_requested_nm=3.5))
    rows={("ak70","corrected"):entry(True,.86),("ak80","corrected"):entry(False,1.19),
          ("ak80","uncorrected"):entry(False,1.19)}
    selection=study.choose(rows)
    assert selection["joint"]["selected"]==["ak70","corrected"]
    assert all(selection[k]["selected"] is None for k in ("design_only","calibration_only","baseline"))
    assert ["ak70","uncorrected"] in selection["design_only"]["unknown"]
    rows["ak70","corrected"]["summary"]["checks"].pop("torque_budget")
    assert study.choose(rows)["joint"]["selected"] is None


def test_reused_motion_matches_source_release_reference_and_gates():
    arch,original=map(study.io.pinned,(study.AK70_ROWS,study.prior.transfer.AK70))
    study.feedback.validate(arch)
    state=study.prior.transfer.release(original)
    for m in study.MODES:
        c=arch["cases"][m]
        study.enc.comparison.verify_trace(c["run"],state)
        assert c["run"]["source_reference_sha256"]==original["run"]["source_reference_sha256"]
        assert set(c["summary"]["checks"])==study.GATES
    assert arch["cases"]["corrected"]["summary"]["status"]=="passed"
    assert arch["cases"]["uncorrected"]["summary"]["status"]=="failed"


def test_budget_replay_never_uses_unexamined_trials():
    checks=dict.fromkeys(study.GATES,True)
    rows={(d,m):dict(mass_kg=1 if d=="ak70" else 2,
                     summary=dict(status="passed" if (d,m)==("ak70","corrected") else "failed",
                                  checks=checks if (d,m)==("ak70","corrected") else {**checks,"tracking":False},
                                  peak_requested_nm=3.7))
          for d in ("ak70","ak80") for m in study.MODES}
    replay=study.budget_replay(rows)["budgets"]
    assert replay["joint"]["2"]["selected"] is None
    assert replay["joint"]["3"]["selected"] is None
    assert replay["joint"]["4"]["selected"]==["ak70","corrected"]
    assert replay["design_only"]["4"]["used_slots"]==2
    del rows["ak70","corrected"]
    assert study.budget_replay(rows)["budgets"]["joint"]["4"]["missing"]==[["ak70","corrected"]]
