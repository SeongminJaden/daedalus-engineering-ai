import copy
import json

from projects.manipulator import embodiment_riser_bracket_designs as model


def test_pareto_frontier_handles_ties_strict_dominance_and_infeasibility():
    def design(name,values,eligible=True):
        return dict(design=name,eligible=eligible,worst_observed={k:dict(value=v) for k,v in zip(model.OBJECTIVES,values)})
    rows=[design("a",(2,2,2,2)),design("tie",(2,2,2,2)),design("trade",(3,1,1,1)),
          design("dominated",(3,2,2,2)),design("infeasible",(0,0,0,0),False)]
    assert model.rank(rows)==["a","tie","trade"]
    assert rows[3]["dominated_by"]==["a","tie","trade"] and not rows[4]["objective_ranks"]


def test_archive_links_worst_witnesses_and_excludes_missing_phase_or_torque():
    fixture=model.phase.previous.fixed.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    archive=json.loads((fixture.ROOT/"embodiment-riser-bracket-designs-v1.json").read_bytes())
    assert model.study()==archive
    assert len(archive["frontier"])==2
    for d in archive["designs"]:
        for k,v in d["worst_observed"].items():
            assert v["value"]==max(r[k] for r in d["phase_cases"])
            assert v["velocity_phases"]==[r["velocity_phase"] for r in d["phase_cases"] if r[k]==v["value"]]
    thin=fixture.load(*next(iter(model.SOURCES.items())))
    missing=copy.deepcopy(thin)
    del missing["zero"]
    out=model.summarize("d",{},.8,missing,thin["limits"])
    assert not out["eligible"] and not out["worst_observed"]
    assert out["failure_reasons"]==["forearm_mass","zero:missing_case"]
    thin["half"]["outcome"]["rigid"]["minimum_requested_torque_margin_nm"]=-.1
    assert not model.summarize("d",{},.78,thin,thin["limits"])["eligible"]
