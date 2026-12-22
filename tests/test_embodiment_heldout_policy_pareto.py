import json
import pytest
from projects.manipulator import embodiment_heldout_policy_pareto as study


def test_policy_tradeoffs_exact_ties_and_invalid_objectives():
    def row(key,teacher,clone,mass=1.):
        return dict(design_sha256=key,forearm_mass_kg=mass,peak_root_normal_stress_pa=2.,
                    peak_transverse_deflection_m=.001,teacher_sites_passed=teacher,clone_sites_passed=clone)
    rows=[row("a",2,3),row("b",3,2),row("c",2,2),row("d",2,3)]
    assert study.dominators(rows)=={"a":[],"b":[],"c":["a","b","d"],"d":[]}
    with pytest.raises(ValueError):
        study.dominators([row("a",2,3,float("nan"))])


def test_archives_frontier_nulls_and_paired_counts():
    result=study.study()
    file=study.structure.retarget.bc.ROOT/"embodiment-heldout-policy-pareto-v1.json"
    assert result==json.loads(file.read_text())
    assert len(result["frontier"])==6
    for c in result["candidates"]:
        counts=(c["teacher_sites_passed"],c["clone_sites_passed"])
        assert counts==((3,3) if c["length_m"]>.18 else (2,2))
        assert all(len(sites)==4 for sites in c["pose_roster"].values())
        assert sum(r["static_assessed"] for sites in c["pose_roster"].values() for r in sites)==sum(counts)
        if .16<c["length_m"]<.17:
            competitor,=[r for r in result["candidates"] if r["wall_mm"]==c["wall_mm"] and r["length_m"]<.15]
            assert c["dominated_by"]==[competitor["design_sha256"]]
        else:
            assert c["dominated_by"]==[] and c["design_sha256"] in result["frontier"]
