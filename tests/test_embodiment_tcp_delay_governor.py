import json
import pytest
from projects.manipulator import embodiment_tcp_delay_governor as governor


def test_regeneration_and_unchanged_parent_traces():
    d = governor.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==governor.ARCHIVE.read_bytes()
    assert len(d["rows"])==36
    for r in d["rows"]:
        if r["ceiling_n"]==1.2 or r["condition"]=="nominal":
            assert r["trace_sha256"]==r["parent_guarded_trace_sha256"]
        assert r["raw_task_pass"]==(r["condition"]=="nominal")


def test_all_wall_and_delay_requirements_and_missing_coverage():
    d=json.loads(governor.ARCHIVE.read_text())
    assert governor.select(d["rows"])["all_tested_delays"]["feasible_ceilings_n"]==[.9,1.05]
    for subset in (d["rows"][:-1],d["rows"]+[d["rows"][0]]):
        with pytest.raises(ValueError,match="roster"):
            governor.select(subset)
    failed=[dict(r,cap_pass=False) if r["wall_mm"]=="4.0" and r["delay_ms"]==5 else r for r in d["rows"]]
    assert governor.select(failed)["all_tested_delays"]["largest_passing_ceiling_n"] is None


def test_achieved_force_against_raw_and_governed_targets():
    d=json.loads(governor.ARCHIVE.read_text())
    r=next(r for r in d["rows"] if r["wall_mm"]=="4.0" and r["delay_ms"]==5 and r["condition"]=="overload" and r["ceiling_n"]==1.05)
    parent=json.loads(governor.delay.ARCHIVE.read_text())
    m=parent["cases"]["4.0"]["effective_mass_kg"]
    raw=governor.delay.simulate(m,.03,1600.,1.5,1.05,True,delay_ticks=5)
    last=raw["samples"][-51:]
    assert r["raw_tail_max_error_n"]==max(abs(p["force_n"]-2) for p in last)
    assert r["governed_tail_max_error_n"]==max(abs(p["force_n"]-1.05) for p in last)
    assert r["cap_pass"] and r["governed_task_pass"] and not r["raw_task_pass"]
