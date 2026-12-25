import json
import pytest
from projects.manipulator import embodiment_tcp_contact_control as control


def test_archive_regeneration_and_matched_controls():
    report = control.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==control.ARCHIVE.read_bytes()
    for case in report["cases"].values():
        nominal,overload = (case["conditions"][key] for key in ("nominal","overload"))
        assert nominal["guarded"]["samples"]==nominal["direct"]["samples"]
        assert nominal["direct"]["raw_task_pass"]
        assert not overload["direct"]["cap_pass"]
        assert overload["guarded"]["governed_task_pass"] and not overload["guarded"]["raw_task_pass"]


def test_signed_energy_and_step_refinement():
    coarse = control.simulate(.347,.03,1600.,1.5,2.,True)
    fine = control.simulate(.347,.03,1600.,1.5,2.,True,substeps=8)
    assert abs(coarse["energy_balance_error_j"])<1e-8
    assert abs(fine["energy_balance_error_j"])<abs(coarse["energy_balance_error_j"])
    assert abs(fine["sampled_peak_force_n"]-coarse["sampled_peak_force_n"])<.0001
    for r in coarse["samples"]:
        assert r["force_n"] == 1600.*max(0.,r["position_m"])
        if r["command_n"] is not None:
            expected = 1.2+.5*(1.2-r["force_n"])-28*r["velocity_m_s"]
            assert r["command_n"]==pytest.approx(max(-3.,min(3.,expected)))


def test_excess_kinetic_energy_latches_shutdown_and_retains_failure():
    run = control.simulate(.347,.25,1600.,1.5,.75,True)
    assert run["trip_latched"] and not run["cap_pass"] and not run["raw_task_pass"]
    trip = next(r["tick"] for r in run["samples"] if r["tripped"])
    assert all(r["command_n"]==0 and r["tripped"] for r in run["samples"][trip:-1])
    assert run["samples"][-1]["command_n"] is None
    with pytest.raises(ValueError):
        control.simulate(.347,.03,-1.,1.5,.75,True)
