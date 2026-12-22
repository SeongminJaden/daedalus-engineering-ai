import json
import pytest
from projects.manipulator import embodiment_development_loaded_pareto as model


def test_archive_reproduction_and_all_designs():
    doc=json.loads((model.prior.model.DATA/"embodiment-development-loaded-pareto-v1.json").read_text())
    assert doc.pop("content_sha256")==model.prior.model._digest(doc)==model.study()["content_sha256"]
    assert len(doc["cases"])==9 and len(set(doc["pareto_design_sha256"]))==3
    for c in doc["cases"]:
        assert [r["step"] for r in c["samples"] if r["effective"] is None]==[0,27]
        assert len(c["samples"])==28
        assert (c["design_sha256"] in doc["pareto_design_sha256"])==(c["length_m"]<.15)


def test_equal_objectives_and_incomplete_values():
    a={k:1. for k in model.METRICS}
    rows=[dict(a,design_sha256="a"),dict(a,design_sha256="b"),dict(a,mass_kg=2.,design_sha256="c")]
    assert model.frontier(rows)==["a","b"]
    with pytest.raises(ValueError):
        model.frontier([dict(a,mass_kg=float("nan"),design_sha256="missing")])
