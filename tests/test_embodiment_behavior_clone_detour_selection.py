import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_selection as model


def test_archive_and_design_choices():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-selection-v1.json"
    archive=json.loads(path.read_text())
    assert model.study()==archive
    cases=archive["examples"]
    assert cases["broad"]["strict"]["selected"]==cases["broad"]["extended"]["selected"]==["2mm"]
    assert cases["lower_stress"]["strict"]["selected"]==[]
    assert cases["lower_stress"]["extended"]["selected"]==["3mm"]
    assert cases["lower_mass_and_stress"]["extended"]["status"]=="no_feasible_design"
    assert archive["designs"]["3mm"]["original_statuses"]==["budget_exhausted"]*2


def test_exact_boundary_and_nonfinite_evidence_or_caps():
    rows=model.roster()
    caps={key:rows["2mm"][key] for key in model.DEFAULT_CAPS}
    out=model.select(rows,"strict",caps)
    assert out["selected"]==["2mm"] and set(out["checks"]["2mm"]["margins"].values())=={0}
    for invalid in (float("nan"),float("inf"),-1):
        with pytest.raises(ValueError):
            model.select(rows,"extended",dict(caps,elapsed_s=invalid))
        bad=dict(rows,**{"2mm":dict(rows["2mm"],elapsed_s=invalid)})
        assert model.select(bad,"strict",caps)["checks"]["2mm"]["margins"]["elapsed_s"] is None
