import json
import pytest
from projects.manipulator import embodiment_behavior_clone_start_dispatch as m


def test_frozen_reuse_and_stop_costs():
    d=m.study()
    assert d==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-start-dispatch-v1.json").read_text())
    stopped=m.fb.dynamics.load(m.STOPPED,d["stopped_sha256"])
    for w,overhead in ((2,158),(3,141)):
        label=f"{w}mm"
        row=d["cases"][label]
        assert row["first_update_replayed"] and row["phase_ticks"]==[96,40,72]
        assert row["direct_summary"]==stopped["cases"][label]["direct"]
        assert row["acquisition_break_even_s"]==pytest.approx(overhead/48)
        assert all(c["selected_wall_mm"]==w and c["status"]=="matched" for c in row["corner_dispatches"])
        assert row["unknown_offsets"]["status"]=="abstained"
    assert all(c["trajectory_sha256"] is None and c["cycle_s"] is None for c in d["abstention_controls"].values())


def test_mismatched_dispatch_cannot_reuse_trajectory():
    r=m.dispatch({"status":"selected","selected_wall_mm":2},"3mm",{2:"2mm",3:"3mm"})
    assert r["status"]=="unassessed" and r["trajectory_sha256"] is None
