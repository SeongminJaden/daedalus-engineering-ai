import json
import pytest
from projects.manipulator import embodiment_focus_ladder_wall_tolerance as study


def test_regeneration_without_controller_or_simulation(monkeypatch):
    def stop(*args,**kwargs):
        pytest.fail("No integration or policy query is needed")
    monkeypatch.setattr(study.ladder.rail.edge,"execute",stop)
    monkeypatch.setattr(study.rotor.loaded.replay.SCHEDULE.servo,"midpoint_step",stop)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_analytical_mass_monotonicity_and_parent_parity():
    data=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.ladder.ARCHIVE.read_bytes())
    gauges=[str(w) for w in study.WALLS]
    for w in gauges:
        beam=data["geometry"][w]["beam"]
        t=float(w)/1000
        area=.04*.08-(.04-2*t)*(.08-2*t)
        assert beam["mass_kg"]==pytest.approx(2700*area*beam["length_m"])
    for k,c in data["cases"].items():
        for leg,source in zip(c["legs"],parent["task"]["cases"][k]["modes"]["adapted"]["legs"],strict=True):
            run=source["outcome"]["run"]
            assert leg["load_count"]==len(run["beam"])==32 and leg["trace_sha256"]==run["trace_sha256"]
            r=leg["gauges"]
            assert r["3.5"]["stress"]["stress_pa"]==pytest.approx(run["stress_pa"])
            assert r["3.5"]["displacement"]["displacement_m"]==pytest.approx(run["displacement_m"])
            for metric,key in (("stress","stress_pa"),("displacement","displacement_m")):
                values=[r[w][metric][key] for w in gauges]
                assert values==sorted(values,reverse=True)
            for w in gauges:
                assert min(p["distance_mm"] for p in r[w]["terminal_stock"]["pairs"])>=r[w]["stock_gap_lower_mm"]-1e-7


def test_nulls_and_minimum_wall():
    assert study.samples(None,None,None) is None
    assert study.samples({"trace":[]},None,None) is None
    r=study.screen([{"gauges":None}],dict(mass_kg=1.3,stress_pa=100000))
    assert r["structural_status"]=="unassessed" and r["variant_torque_feasibility"] is None
    d=json.loads(study.ARCHIVE.read_bytes())
    assert min(d["gauge_points_mm"])==d["minimum_illustrative_wall_mm"]
    assert all(r["pooled"]["assessment"] is None for k,r in d["scenario_comparisons"].items() if k in ("lower_stress","twenty_percent_torque_reserve"))
