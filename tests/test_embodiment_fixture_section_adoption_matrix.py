from fractions import Fraction
import json
import math

from projects.manipulator import embodiment_fixture_section_adoption_matrix as s


def test_two_missing_half_origin_cells_only(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda wall,**kw:(wall,kw))
    assert s.NEW==(5.90,5.92)
    for r in s.NEW:
        assert s.simulate(r)==(5.90,dict(controller_wall_mm=r,velocity_phase=.5,support=1_806_542.1,adoption_updates=3))


def test_six_cell_sizing_boundaries_preserve_transfer_verdicts():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-matrix-v1.json").read_bytes())
    assert {(c["indicated_mm"],c["velocity_phase"]) for c in d["cases"]}=={(r,p) for r in (5.88,5.90,5.92) for p in (0.,.5)}
    low=s.ref.frozen("embodiment-fixture-section-adoption-low-v1.json",s.LOW_SHA)
    for row in d["cases"]:
        if row["indicated_mm"]==5.88:
            prior,=(r for r in low["cases"] if r["velocity_phase"]==row["velocity_phase"])
            assert row["frozen_rating_checks"]==prior["rating_checks"]
    for schedule in ("three","four"):
        nominal=d["common_sizing"][schedule]["minimum_nominal_nm_rad"]
        retained=Fraction(nominal)*9/10
        bounds=[r["intervals"][schedule] for r in d["cases"]]
        assert all(lo<=retained and (hi is None or nominal<=hi) for lo,hi in bounds)
        assert Fraction(math.nextafter(nominal,-math.inf))*9/10<max(lo for lo,_ in bounds)
