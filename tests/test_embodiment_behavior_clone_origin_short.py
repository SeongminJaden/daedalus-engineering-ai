import json
import pytest

from projects.manipulator import embodiment_behavior_clone_origin_short as m


def test_task_identity_and_missing_contrasts():
    short,origin,pair=m.registered()
    assert pair["task_id"]==origin["task_id"]!=short["task_id"]
    assert pair["design_sha256"]==short["short_design_sha256"]!=origin["design_sha256"]
    assert m.subtract(None,1.) is None and m.subtract(1.,None) is None


def test_interactions_and_refinement_replay():
    report=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-origin-short-v1.json").read_text())
    m.fb.bc.verify(report)
    for i,row in enumerate(report["comparisons"]):
        for origin in ("other","previous"):
            values=row[origin+"_endpoints_um"]
            c=row[origin+"_contrasts_um"]
            assert c==m.prior.contrasts(values["reference"],values["short"])
        d=row["other_minus_previous_contrasts_um"]
        assert d["interaction"]==pytest.approx(d["short_minus_reference_learned"]-d["short_minus_reference_teacher"])
        for name in m.NAMES:
            run=report["runs"][name][i]
            assert run["endpoint_goal_error_m"]*1e6==row["other_endpoints_um"]["short"][name]
            assert run["plant_dt_s"]==1/row["plant_hz"]
    for key,rechecks in report["contrast_refinements"].items():
        for metric,entry in rechecks.items():
            assert entry["change_um"]==report["comparisons"][1][key][metric]-report["comparisons"][0][key][metric]
            assert entry["within_tolerance"]==(abs(entry["change_um"])<=2.)
