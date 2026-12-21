import json

from projects.manipulator import embodiment_behavior_clone_short as m


def test_interaction_sign_and_missing_endpoint():
    a={"teacher":20.,"learned":25.}
    b={"teacher":15.,"learned":18.}
    result=m.contrasts(a,b)
    assert result["interaction"]==-2.
    assert result["interaction"]==result["short_learned_minus_teacher"]-result["reference_learned_minus_teacher"]
    b["teacher"]=None
    partial=m.contrasts(a,b)
    assert partial["interaction"] is None and partial["short_learned_minus_teacher"] is None
    assert partial["short_minus_reference_learned"]==-7.


def test_pair_and_refinements_link_to_sources():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-short-v1.json").read_text())
    m.fb.bc.verify(doc)
    previous,pair,goal=m.matched_pair()
    assert pair["task_id"]==previous["task_id"]==doc["task_id"]
    assert doc["goal_base_m"]==goal and pair["design_sha256"]!=previous["design_sha256"]
    assert pair["forearm_change_m"]==-.02 and doc["reference_file_sha256"]==m.SOURCE_SHA
    for i,row in enumerate(doc["comparisons"]):
        assert row["contrasts_um"]==m.contrasts(row["endpoints_um"]["reference"],row["endpoints_um"]["short"])
        for policy,runs in doc["short_runs"].items():
            old=previous["runs"][policy][i]
            assert row["endpoints_um"]["reference"][policy]==old["endpoint_goal_error_m"]*1e6
            assert runs[i]["plant_dt_s"]==old["plant_dt_s"]==1/row["plant_hz"]
            assert [s["time_s"] for s in runs[i]["samples"]]==[s["time_s"] for s in old["samples"]]
    for k,d in doc["contrast_refinement_change_um"].items():
        assert d==doc["comparisons"][1]["contrasts_um"][k]-doc["comparisons"][0]["contrasts_um"][k]
        assert doc["contrast_within_tolerance"][k]==(abs(d)<=2.)
