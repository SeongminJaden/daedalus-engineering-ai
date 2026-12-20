import json
import numpy as np
import pytest
from projects.manipulator import embodiment_fixture_section_trace as s
from projects.manipulator.embodiment_fixture_section_tracking import section_arm,terms


def test_archived_heavy_states_reproduce_applied_effort():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-trace-v1.json").read_bytes())
    spec=s.ref.load_spec((s.ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    arm=section_arm(s.ref.inputs(s.CELL[1],s.CELL[0])[0],d["section_mm"])
    states=d["states"]
    assert [r["tick"] for r in states]==list(range(768))
    assert all(l["applied_nm"]==r["applied_nm"] for l,r in zip(states[::2],states[1::2]))
    for tick in (0,98,384,767):
        r=states[tick]
        q,v,a=(np.array(r[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        m,b=terms(arm,q,v,d["physical_payload_kg"],spec["controller"]["known_payload_center_tool_m"])
        assert m@a+b==pytest.approx(r["applied_nm"],abs=1e-9)


def test_heavy_screen_uses_same_design_and_support():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-trace-v1.json").read_bytes())
    previous=s.ref.frozen("embodiment-fixture-section-screen-v1.json",s.SECTION_SHA)
    assert d["prescribed"]==previous["cases"][-1]
    assert d["exact_rigid_replay"]
    for key in ("mass_kg","principal_inertias_at_com_kg_m2","width_height_wall_mm"):
        assert d["prescribed"][key]==d["tracked"][key]
    for p in d["tracked"]["peaks"].values():
        assert p["time_s"]==d["states"][p["tick"]]["time_s"]
