import pytest

from projects.manipulator import embodiment_annular_opposite_high_repeat as study


@pytest.mark.parametrize("change",[None, "reset", "reference", "duty", "torque", "predecessor"])
def test_achieved_high_return_required(change):
    ret,out=[study.w.io.read(study.w.io.ROOT,*r) for r in (study.SOURCE,study.returning.SOURCE)]
    if change=="reset":
        ret["eligible_handoff"]=out["segments"][0]["start"]
    elif change=="reference":
        ret["low_reference_sha256"]="different"
    elif change=="duty":
        ret["four_second_rms_nm"][1]+=.001
    elif change=="torque":
        ret["checks"]["torque_budget"]=False
    elif change=="predecessor":
        ret["predecessor_trace_sha256"]=ret["run"]["trace_sha256"]
    if change:
        with pytest.raises(ValueError):
            study.return_handoff(ret,out)
    else:
        state,runs=study.return_handoff(ret,out)
        assert sum(map(study.commands,runs))==128
        assert state==ret["achieved_terminal"] and state!=out["segments"][0]["start"]


def test_failed_outward_has_no_successor():
    assert study.return_handoff({"status":"blocked_index"},{"passed":False})==(None,[])


def test_archived_six_second_duty_and_reference_pairing():
    import math

    ret, out, result = [study.w.io.read(study.w.io.ROOT, *r) for r in (
        study.SOURCE, study.returning.SOURCE,
        ("embodiment-annular-opposite-high-repeat-v1.json",
         "852b048b9def47ebbcb3460e33acc0bdaf0be0ee087e02b83df4f253a7141a22"))]
    state, runs = study.return_handoff(ret, out)
    for donor, row in zip(out["segments"], result["segments"], strict=True):
        run = row["run"]
        assert row["start"] == state and all(row["checks"].values())
        assert row["predecessor_trace_sha256"] == runs[-1]["trace_sha256"]
        assert run["source_reference_sha256"] == donor["run"]["source_reference_sha256"]
        study.w.arc.arms.loaded.enc.comparison.verify_trace(run, state)
        state = study.w.repeat.returning.accounting.state(run["trace"][-1])
        runs.append(run)
    assert state == result["eligible_terminal"] == result["terminal"]
    torque = [t["command"]["applied_nm"][1] for r in runs for t in r["trace"] if t["command"]]
    assert len(torque) == 192
    rms = math.sqrt(sum(v*v for v in torque)/len(torque))
    assert rms == pytest.approx(result["six_second_rms_nm"][1], abs=1e-12)
    assert rms < result["shoulder_rms_cap_nm"]
