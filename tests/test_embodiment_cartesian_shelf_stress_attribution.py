from itertools import product
from pathlib import Path
import json

import pytest

from projects.manipulator import embodiment_cartesian_shelf_stress_attribution as study


def test_signed_corner_extremum_and_symmetric_substitution():
    a = dict(section=dict(area_m2=2.,modulus_y_m3=3.,modulus_z_m3=4.),
             load=dict(force_n=[-6.,0.,0.],moment_nm=[0.,9.,-8.]),wall_mm=4,time_s=.025,side="right")
    b = dict(a,section=dict(area_m2=1.,modulus_y_m3=2.,modulus_z_m3=3.),
             load=dict(force_n=[5.,0.,0.],moment_nm=[0.,-8.,6.]),wall_mm=2)
    expected = max(abs(-6/2 + sy*9/3 - sz*(-8)/4) for sy,sz in product((-1,1),repeat=2))
    assert study.stress(a["section"],a["load"])["total"] == expected
    ab, ba = study.compare(a,b), study.compare(b,a)
    for k in (*study.TERMS,"total"):
        e = ab["effects"][k]
        assert e["section_pa"]+e["effective_load_pa"] == pytest.approx(e["actual_change_pa"])
        assert e["section_pa"] == pytest.approx(-ba["effects"][k]["section_pa"])
        assert e["effective_load_pa"] == pytest.approx(-ba["effects"][k]["effective_load_pa"])
    with pytest.raises(ValueError,match="event"):
        study.compare(a,dict(b,side="left"))


def test_rebuild_from_all_archived_peak_witnesses():
    out = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-stress-attribution-v1.json"
    result = study.study()
    assert out.read_text() == json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n"
    assert len(result["groups"])==8 and result["sources"][study.SOURCE[0]]==study.SOURCE[1]
    src = study.wall.base.retime.policy.segments.load(*study.SOURCE)
    for g in result["groups"]:
        for r in g["witnesses"]:
            cell, = (c for c in src["cells"] if c["wall_mm"]==r["wall_mm"] and
                     (c["record_id"],c["policy"])==(g["record_id"],g["policy"]))
            run, = (x for x in cell["runs"] if x["plant_hz"]==g["plant_hz"])
            w = run["peaks"]["peak_stress_pa"]
            assert r["peak_sha256"]==study.wall.digest(w)
            assert study.stress(r["section"],r["load"])["total"] == pytest.approx(w["peak_stress_pa"],abs=1e-7,rel=0)
        for comparison in g["comparisons"]:
            e = comparison["effects"]
            assert e["total"]["section_pa"] > e["total"]["actual_change_pa"] > 0 > e["total"]["effective_load_pa"]
            assert e["bending_about_z"]["actual_change_pa"] > .9*e["total"]["actual_change_pa"]
