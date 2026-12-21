import json

from projects.manipulator import embodiment_behavior_clone_refinement as m


def test_paired_change_can_converge_while_endpoints_do_not():
    rows=m.compare([(48,{"learned":20.,"teacher":10.}),(96,{"learned":23.,"teacher":13.}),
                    (192,{"learned":23.,"teacher":15.}),(384,{"learned":None,"teacher":16.})])
    assert rows[0]["within_tolerance"]=={"learned":False,"teacher":False,"learned_minus_teacher":True}
    assert rows[0]["status"]=="inconclusive"
    assert rows[1]["status"]=="within_tolerance"
    assert rows[1]["signed_change_um"]["learned_minus_teacher"]==-2.
    assert rows[2]["status"]=="unassessed"
    assert rows[2]["within_tolerance"]["learned_minus_teacher"] is None


def test_frozen_refinement_checks_and_control_clock():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-refinement-v1.json").read_text())
    m.fb.bc.verify(doc)
    old=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    assert doc["pair_id"]==old["pair_id"]
    for i,hz in enumerate((192,384)):
        row=doc["successive_refinements"][i+1]
        assert row["to_hz"]==hz
        for name,new in doc["new_runs"].items():
            run=new[i]
            assert run["plant_dt_s"]==1/hz and run["matched_tick_count"]==73
            assert [s["time_s"] for s in run["samples"]]==[s["time_s"] for s in old["results"][name]["fine"]["samples"]]
            assert row["endpoint_errors_um"][name]==run["endpoint_goal_error_m"]*1e6
