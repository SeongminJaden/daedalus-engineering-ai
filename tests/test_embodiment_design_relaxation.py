from itertools import product
import json
import math
import pytest

from projects.manipulator import embodiment_design_relaxation as s
from projects.manipulator.embodiment_design_benchmark import ref


def test_example_against_independent_cartesian_grid():
    args=dict(mass_cap_kg=.79,stiffness_cap_nm_rad=2030000.,tracking_cap_m=.00842)
    out=s.relax(**args)
    assert out==json.loads((ref.ROOT/"embodiment-design-relaxation-v1.json").read_bytes())
    source=s.query(**args)
    dimensions=list(s.CAPS)
    levels=[{max(source["limits"][k],r["actual"][k]) for r in source["candidates"]} | {source["limits"][k]} for k in dimensions]
    possible={p for p in product(*levels) if any(all(r["actual"][k]<=v for k,v in zip(dimensions,p))
                                                   for r in source["candidates"])}
    frontier={p for p in possible if not any(q!=p and all(x<=y for x,y in zip(q,p)) for q in possible)}
    assert {tuple(r["revised_limits"][k] for k in dimensions) for r in out["suggestions"]}==frontier
    assert len(frontier)==3 and len(out["evaluated_design_ids"])==4
    for r in out["suggestions"]:
        for k,delta in r["increases"].items():
            if delta>0:
                caps={s.CAPS[key]:v for key,v in r["revised_limits"].items()}
                caps[s.CAPS[k]]=math.nextafter(caps[s.CAPS[k]],-math.inf)
                assert not s.query(**caps)["qualifying_designs"]


def test_equal_repair_ties_and_feasible_input():
    out=s.relax(mass_cap_kg=.75)
    only,=out["suggestions"]
    assert only["minimal_for_designs"]==["wall-5.90mm-updates-3","wall-5.90mm-updates-4"]
    assert only["revised_limits"]["worst_transfer_rms_m"] is None
    assert list(only["increases"])==["forearm_mass_kg"]
    assert only["qualifying_designs"]==only["minimal_for_designs"]
    feasible=s.relax(mass_cap_kg=only["revised_limits"]["forearm_mass_kg"])
    assert feasible["status"]=="already_feasible" and not feasible["suggestions"]
    with pytest.raises(ValueError):
        s.relax(stiffness_cap_nm_rad=math.nan)
