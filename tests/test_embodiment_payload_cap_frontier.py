import math
from projects.manipulator import embodiment_payload_cap_frontier as p


def test_regeneration_and_direct_thresholds():
    data=p.audit()
    assert p.receipt.dataset.encoded(data).encode()==p.ARCHIVE.read_bytes()
    assert data["pareto"]==["3.5","4.0"]
    view=p.receipt.dataset.read(p.receipt.dataset.ARCHIVE,"design_selection")
    for metric,sweep in data["sweeps"].items():
        for cut in sweep["intervals"][1:]:
            value=cut["lower_inclusive"]
            for cap in (math.nextafter(value,-math.inf),value,math.nextafter(value,math.inf)):
                passing=[]
                for wall in ("3.5","4.0"):
                    marks=[m for m in view["marks"].values() if view["groups"][m["group_id"]]["wall_mm"]==wall]
                    if all(m["metrics"][metric]<=cap for m in marks):
                        passing.append(wall)
                assert next(r["feasible"] for r in sweep["direct_checks"] if r["cap"]==cap)==passing


def test_dominance_ties_and_failures():
    d=p.audit()
    scores=d["scores"]
    for w in scores:
        scores[w]["peaks"]=dict.fromkeys(p.OBJECTIVES,1.)
    assert p.frontier(scores)==["3.5","4.0"]
    scores["4.0"]["peaks"]["tracking_m"]=2.
    assert p.frontier(scores)==["3.5"]
    scores["3.5"].update(status="unassessed",missing=[{"site":1}])
    scores["4.0"].update(status="failed",failures=[{"status":"failed"}])
    assert p.frontier(scores)==[]
    assert p.intervals(scores,d["registered_caps"],"stress_pa")[0]["feasible"]==[]


def test_other_caps_remain_fixed():
    d=p.audit()
    caps=dict(d["registered_caps"],mass_kg=1.30)
    rows=p.intervals(d["scores"],caps,"stress_pa")
    assert all("4.0" not in r["feasible"] for r in rows)
    assert rows[-1]["minimum_mass_choice"]=="3.5"
    for gauge,w in d["witnesses"].items():
        assert w["stress_pa"]["payload_g"]==150 and w["tracking_m"]["payload_g"]==125
