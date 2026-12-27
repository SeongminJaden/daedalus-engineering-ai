from projects.manipulator import embodiment_frame_cam_follower_choice as study


def test_historical_rejection_precedes_both_policy_queries(monkeypatch):
    def forbidden(*args):
        raise AssertionError("Excluded geometry cannot query a policy")
    monkeypatch.setattr(study.learned,"predict",forbidden)
    monkeypatch.setattr(study.cube.adapter,"predict",forbidden)
    d=study.report()
    assert study.io.digest(d["registration"])==d["registration_sha256"]
    assert d["registration"]["fixture"]["goal_m"]==[.425,.240,.145]
    assert len(d["rows"])==4 and d["selected_static"] is None
    for r in d["rows"]:
        assert r["status"]=="excluded" and r["admission"]["historical_goal_gap_m"]<.020
        assert r["static"] is None and r["dynamic_outcome"] is None


def test_static_choice_skips_failed_and_uses_mass_then_goal_error():
    rows=[dict(design="short",mass_kg=1.,policy=p,status="static_pass",static={"error_m":e})
          for p,e in (("regression",.00008),("radial",.00001))]
    rows.append(dict(rows[1],design="nominal",mass_kg=1.1,static={"error_m":0.}))
    assert study.choose(rows)==["short","radial"]
    rows[1]["status"]="static_fail"
    assert study.choose(rows)==["short","regression"]
