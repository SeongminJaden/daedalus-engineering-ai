import json
import pytest


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    from projects.manipulator import embodiment_key_tray_nominal_20tick as study
    result=study.audit()
    path=tmp_path_factory.mktemp("key-tray-nominal")/"report.json"
    path.write_text(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
    print("Replay report:",path)
    return study,result


def test_own_loaded_release_and_matched_command(case):
    s,d=case
    pin=s.source.radial.previous.pinned
    base=pin(s.nominal16_source.ARCHIVE,s.CONTROL_SHA)
    paired=pin(s.trial20_source.ARCHIVE,s.MATCHED_SHA)
    assert d["release"]==base["release"]!=paired["release"]
    for k in ("policy_sha256","exclusions_sha256","goals_mm","selection_caps","limits","task","new_ticks"):
        assert d["receipt"]["body"][k]==paired["receipt"]["body"][k]
    assert d["legs"][0]["ik"]==base["legs"][0]["ik"] and d["legs"][0]["policy"]==base["legs"][0]["policy"]
    assert d["original_trace_sha256"][1] is None
    assert d["scores"]["primary_first_mark"]["original_schedule"]==base["first_mark_result"]


def test_actual_handoff_loads_and_support(case):
    s,d=case
    state=d["release"]
    for leg in d["legs"]:
        assert leg["start"]==state
        if state is None:
            assert leg["run"] is leg["policy"] is None and leg["status"]=="blocked"
            continue
        run=leg["run"]
        if run:
            assert run["ticks"]==20 and min(min(v.values()) for v in leg["training_separation"].values())>=.004
            assert run["stress_pa"]==max(b["stress_pa"] for b in run["beam"])
            assert run["peak_requested_nm"]==max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
        phase,state=s.design.prior.phase(run,state,20,s.design.prior.MARK)
        if phase["metrics"] and (phase["metrics"]["stress_pa"]>95000 or phase["metrics"]["requested_nm"]>4):
            state=None


def test_original_deadline_witnesses(case):
    _,d=case
    for i,(old,tick,local) in enumerate(zip(d["original_deadline_samples"],[96,112],[16,12],strict=True)):
        assert old["global_time_s"]==tick/32
        run=d["legs"][i]["run"]
        if run:
            assert old["error_m"]==run["trace"][local]["error_m"]
        else:
            assert old["error_m"] is None
    for score in d["scores"].values():
        old=score["candidate_at_original_budget"]
        new=score["candidate_at_revised_budget"]
        assert old["measured"]==new["measured"]
        if new["complete_elapsed_s"] is not None:
            assert "deadline_s" in old["failures"] and "deadline_s" not in new["failures"]
