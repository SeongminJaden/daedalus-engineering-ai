import json
import hashlib
from pathlib import Path


def test_failure_never_yields_state():
    from projects.manipulator import embodiment_independent_reset_pair as trial
    mid=trial.io.pinned(trial.cap.NOMINAL)
    run=mid["phases"]["hold"]["run"]
    state,errors=trial.gated_phase(run,"hold",mid["task_protocol"]["caps"],mid["identity"]["mass_kg"])
    assert state==mid["release"] and not errors
    modified=dict(run,checks=dict(run["checks"],terminal_speed=False))
    state,errors=trial.gated_phase(modified,"hold",mid["task_protocol"]["caps"],mid["identity"]["mass_kg"])
    assert state is None and "terminal_speed" in errors


def test_both_traces_from_sealed_reset_and_distinct_from_prior():
    from projects.manipulator import embodiment_independent_reset_pair as t
    archive=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-reset-pair-v1.json"
    raw=archive.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="f6c1f915fb7add178ed569c113a840ce17c10c004f16b7777969528138134406"
    report=json.loads(raw)
    p=report["protocol"]
    assert report["protocol_sha256"]==t.io.digest(p)
    old_q=t.io.pinned(t.source.parent.PREP)["cases"]["short"]["start_q_rad"]
    assert p["reset"]["q_rad"]==[old_q[0]+.04,*old_q[1:]]
    assert len(report["rows"])==2
    for row,ref in zip(report["rows"],(t.cap.NOMINAL,t.cap.previous.CONTROL),strict=True):
        old=t.io.pinned(ref)
        state=p["reset"]
        for name in ("movement","hold"):
            phase=row["phases"][name]
            if state is None:
                assert phase is None
                continue
            run=phase["run"]
            assert all(run["trace"][0][k]==v for k,v in state.items())
            assert t.io.digest(run["trace"])==run["trace_sha256"]!=old["phases"][name]["run"]["trace_sha256"]
            state,errors=t.gated_phase(run,name,p["caps"],row["identity"]["mass_kg"])
            assert errors==phase["failures"]
        assert state==row["release"]
        if state is None:
            assert row["result"]["status"]=="blocked_commissioning" and row["result"]["run"] is None
        else:
            assert t.io.digest(state)==row["release_sha256"]!=t.io.digest(old["release"])
            assert row["result"]["release_sha256"]==row["release_sha256"]
            if row["result"]["run"]:
                run=row["result"]["run"]
                assert all(run["trace"][0][k]==v for k,v in state.items())
                assert t.io.digest(run["trace"])==run["trace_sha256"]==row["result"]["assessment"]["trace_sha256"]
                assert row["result"]["assessment"]["passed"] is True
