import json
import pytest
from projects.manipulator import embodiment_behavior_clone_route_cost as m


def test_archive_and_paired_timing():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-route-cost-v1.json").read_text())
    m.fb.bc.verify(d)
    old=m.fb.dynamics.load(m.KNOWN,d["known_2mm_sha256"])
    assert d["cases"]["2mm"]["known_route"]==old["cases"]["stopped"]
    inputs=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    for label,r in d["cases"].items():
        assert r["selected"]==inputs["cases"][label]["selected"]
        for key in ("direct","selected","known_route"):
            assert all(r[key]["checks"].values()) and r[key]["four_knots"]["passes_all"]
        c=r["costs"]
        assert c["known_detour_s"]+c["selection_over_known_route_s"]==pytest.approx(c["total_extra_s"])
    replay=d["known_three_replay"]
    h=replay["first_hold"]
    assert h["firsts"]==m.gate.windows(h["poses"],h["commands"],.001)
    assert replay["phase_ticks"][1]==h["firsts"]["combined"]
    assert sum(replay["phase_ticks"])/48==replay["summary"]["cycle_s"]
    assert replay["task_release_state"]["q_rad"]==replay["task"]["control_tick_q_rad"][0]
    assert all(c["clipped"]==0 and c["clearance"] for c in h["commands"])


def test_unreached_costs_preserved():
    assert m.costs(4.,None,7.) is None
    assert m.costs(4.,6.,None) is None
