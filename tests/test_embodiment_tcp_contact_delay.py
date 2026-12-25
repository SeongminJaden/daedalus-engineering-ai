import json
import pytest
from projects.manipulator import embodiment_tcp_contact_delay as delay


def test_causal_sensor_history_actual_scoring_and_command():
    run = delay.simulate(.347,.03,1600.,1.5,2.,True,delay_ticks=5)
    rows = run["samples"]
    for i,r in enumerate(rows):
        expected = rows[i-5]["force_n"] if i>=5 else 0.
        assert r["sensed_force_n"]==expected
        assert r["force_n"]==1600*max(0,r["position_m"])
        if i<300:
            raw = 1.2+.5*(1.2-expected)-28*r["velocity_m_s"]
            assert r["command_n"]==pytest.approx(0. if r["tripped"] else max(-3.,min(3.,raw)))
    assert run["first_exceedance_s"]<run["first_trip_tick"]/1000
    assert run["trip_latched"] and not run["cap_pass"] and not run["governed_task_pass"]


def test_delay_control_and_refusal():
    for bad in (-1,2.5,True):
        with pytest.raises(ValueError):
            delay.simulate(.347,.03,1600,1.5,2.,True,delay_ticks=bad)
    zero = delay.simulate(.347,.03,1600.,1.5,2.,True,delay_ticks=0)
    assert all(r["force_n"]==r["sensed_force_n"] for r in zero["samples"])
    assert zero["governed_task_pass"] and not zero["raw_task_pass"]


def test_byte_parity_and_full_roster():
    report=delay.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==delay.ARCHIVE.read_bytes()
    for arm in report["cases"].values():
        assert len(arm["runs"])==12
        for r in arm["runs"]:
            if r["condition"]=="nominal":
                assert r["raw_task_pass"]
            else:
                assert not r["raw_task_pass"]
                assert r["governed_task_pass"]==(r["controller"]=="guarded" and r["delay_ms"]<5)
