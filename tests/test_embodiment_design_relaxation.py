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


def test_immutable_pair_and_permitted_repairs():
    args=dict(mass_cap_kg=.79,stiffness_cap_nm_rad=2030000.,tracking_cap_m=.00842)
    blocked=s.relax(**args,immutable=("mass","stiffness"))
    assert blocked==json.loads((ref.ROOT/"embodiment-hard-limits-v1.json").read_bytes())
    assert blocked["status"]=="blocked_by_immutable_limits" and blocked["suggestions"]==[]
    conflict,=blocked["minimal_conflicts"]
    assert conflict["constraints"]==["forearm_mass_kg","nominal_stiffness_nm_rad"]
    for key,ids in conflict["qualifying_if_one_removed"].items():
        remaining={s.CAPS[k]:blocked["original_limits"][k] for k in conflict["constraints"] if k!=key}
        assert set(s.query(**remaining)["qualifying_designs"])==set(ids)
    soft=s.relax(**args,immutable="mass")
    assert len(soft["suggestions"])==2 and not soft["minimal_conflicts"]
    for repair in soft["suggestions"]:
        assert repair["increases"]["forearm_mass_kg"]==0 and repair["revised_limits"]["forearm_mass_kg"]==.79


def test_all_minimal_conflicts_and_feasible_hard_cap():
    result=s.relax(mass_cap_kg=0.,stiffness_cap_nm_rad=2050000.,tracking_cap_m=.008412,immutable=("mass","stiffness","tracking"))
    assert [c["constraints"] for c in result["minimal_conflicts"]]==[
        ["forearm_mass_kg"],["nominal_stiffness_nm_rad","worst_transfer_rms_m"]]
    assert s.relax(mass_cap_kg=.81,immutable="mass")["status"]=="already_feasible"
    for names in (("mass","mass"),("unknown",),("stiffness",)):
        with pytest.raises(ValueError):
            s.relax(mass_cap_kg=.81,immutable=names)
