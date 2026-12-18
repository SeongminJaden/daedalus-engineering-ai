import json
import pytest
from projects.manipulator import embodiment_fixture_blend_matrix as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_only_six_missing_development_cells_selected():
    assert len(study.NEW)==6 and len(study.ALL)==8
    assert set(study.NEW).isdisjoint(study.CELLS) and set(study.ALL)==set(study.NEW)|set(study.CELLS)
    with pytest.raises(ValueError):
        study.development_trial(("staggered_slots-01","baseline",0.))


def test_paired_failures_and_opposing_endpoint_changes():
    def protocol(pos,angle,passed):
        return dict(at_4s=None if pos is None else dict(position_norm_m=pos,angle_rad=angle),
                    criterion=dict(ever_qualified=passed))
    row=dict(task_id="panel_rows-01",role="baseline",velocity_phase=0.,
             early_only=protocol(2.,1.,True),blended=protocol(1.,2.,True),late_only=protocol(None,None,False))
    s=study.summarize([row])
    assert s["protocols"]["late_only"]==dict(assigned=1,complete=0,dwell_passes=0,
                                            worst=dict(position_norm_m=None,angle_rad=None))
    assert s["paired"][0]["increased"]==dict(position_norm_m=0,angle_rad=1)
    assert s["paired"][1]["lost_dwell"]==1 and s["paired"][1]["paired_endpoints"]==0


def test_archived_blends_preserved_and_worst_designs_replayed():
    data=json.loads((ROOT/"embodiment-fixture-blend-matrix-v1.json").read_bytes())
    old=study.frozen("embodiment-fixture-refit-blend-v1.json",study.CONTROL_SHA)
    assert all(r in data["cases"] for r in old["cases"])
    assert data["all_cases"]==study.summarize(data["cases"])
    assert len(data["cases"])==8
    for role in ("candidate","baseline"):
        assert data["by_design"][role]==study.summarize([r for r in data["cases"] if r["role"]==role])
