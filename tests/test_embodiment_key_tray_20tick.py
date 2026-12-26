import pytest


@pytest.fixture(scope="module")
def result():
    from projects.manipulator import embodiment_key_tray_20tick as study
    return study,study.audit()


def test_pinned_control_entry_and_clocks(result):
    s,d=result
    control=s.source.radial.previous.pinned(s.original_trial.ARCHIVE,s.CONTROL_SHA)
    b=d["receipt"]["body"]
    assert s.source.digest(b)==d["receipt"]["sha256"]
    assert d["release"]==control["release"]
    assert b["old_ticks"]==[16,16] and b["new_ticks"]==[20,20]
    assert d["original_trace_sha256"]==[leg["run"]["trace_sha256"] for leg in control["legs"]]
    for k in ("goals_mm","policy_sha256","exclusions_sha256","limits","selection_caps"):
        assert b[k]==control["receipt"]["body"][k]
    assert d["legs"][0]["ik"]==control["legs"][0]["ik"]
    assert d["scores"]["primary_first_mark"]["original_schedule"]==control["first_mark_result"]


def test_simulated_handoff_and_old_deadline_samples(result):
    s,d=result
    state=d["release"]
    for i,(leg,local_tick,global_tick) in enumerate(zip(d["legs"],(16,12),(96,112),strict=True)):
        assert leg["start"]==state
        run=leg["run"]
        witness=d["original_deadline_samples"][i]
        assert witness["global_time_s"]==global_tick/32 and witness["local_tick"]==local_tick
        if run is None:
            assert witness["error_m"] is None and not witness["observed"]
        else:
            r=run["trace"][local_tick]
            assert run["ticks"]==20 and witness["state_sha256"]==s.source.digest(r)
            assert witness["error_m"]==r["error_m"] and witness["observed"]
            assert min(min(v.values()) for v in leg["training_separation"].values())>=.004
        p,state=s.design.prior.phase(run,state,20,s.design.prior.MARK)
        if p["metrics"] and (p["metrics"]["requested_nm"]>4 or p["metrics"]["stress_pa"]>95000):
            state=None


def test_measured_peaks_and_deadline_distinction(result):
    _,d=result
    for count,name in ((1,"primary_first_mark"),(2,"exploratory_full_route")):
        new=d["scores"][name]["candidate_at_revised_budget"]
        old=d["scores"][name]["candidate_at_original_budget"]
        assert new["measured"]==old["measured"]
        if new["complete_elapsed_s"] is not None:
            assert new["complete_elapsed_s"]==(80+20*count)/32
            assert "deadline_s" in old["failures"] and "deadline_s" not in new["failures"]
        for leg in d["legs"][:count]:
            if leg["run"]:
                run=leg["run"]
                assert run["stress_pa"]==max(b["stress_pa"] for b in run["beam"])
                assert run["peak_requested_nm"]==max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
