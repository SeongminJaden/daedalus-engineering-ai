import json
import pytest
from projects.manipulator import embodiment_behavior_clone_selected_task as m


@pytest.mark.parametrize("wall,extension",[(2,48),(3,31)])
def test_actual_release_and_full_clock(wall,extension):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-selected-task-v1.json").read_text())
    m.fb.bc.verify(d)
    source=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    label=f"{wall}mm"
    r=d["cases"][label]
    src=source["cases"][label]
    assert r["initial_state"]==src["last_state"]
    assert r["task"]["control_tick_q_rad"][0]==r["initial_state"]["q_rad"]
    assert r["task"]["trace"][0]["speed_m_s"]==pytest.approx(src["final_verification"]["terminal_speed_m_s"])
    assert r["task"]["control_tick_q_rad"][-1]==r["last_state"]["q_rad"]
    assert r["elapsed_ticks"]==dict(first_leg=82,first_hold=72,hold_extension=extension,second_leg=51,final_hold=41,task=72)
    assert r["selected"]["cycle_s"]==sum(r["elapsed_ticks"].values())/48
    assert r["direct"]["cycle_s"]==(96+40+72)/48
    assert r["controller_sha256"]==r["plant_sha256"]==src["plant_sha256"]
    for route in ("selected","direct"):
        assert all(r[route]["checks"].values()) and r[route]["four_knots"]["passes_each"]==[True]*4
        assert r[route]["clipped_updates"]==0 and r[route]["minimum_sampled_gap_m"]>0
