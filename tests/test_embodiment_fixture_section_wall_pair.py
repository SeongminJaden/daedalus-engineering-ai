import json
from fractions import Fraction
import math

from projects.manipulator import embodiment_fixture_section_wall_pair as s


def test_six_discrete_inputs():
    assert len(set(s.CELLS))==6
    for actual in (5.9,6.1):
        assert sorted(round(indicated-plant,2) for plant,indicated in s.CELLS if plant==actual)==[-.02,0.,.02]


def test_nominal_boundary_and_frozen_results():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-pair-v1.json").read_bytes())
    before=s.ref.frozen("embodiment-fixture-section-wall-error-v1.json",s.THIN_SHA)
    sizing=d["sizing"]
    assert sum(r["verified_prior_metrics"] for r in d["cases"])==4
    assert len(d["cases"])==6
    nominal=sizing["minimum_nominal_nm_rad"]
    assert nominal is not None
    low=Fraction(nominal)*9/10
    predecessor=Fraction(math.nextafter(nominal,-math.inf))*9/10
    assert max(r["stiffness_interval_nm_rad"][0] for r in d["cases"])>predecessor
    for r in d["cases"]:
        lo,hi=r["stiffness_interval_nm_rad"]
        assert lo<=low and (hi is None or nominal<=hi)
        assert r["metrics"]["sample_count"]==768
        if (r["actual_mm"],r["indicated_mm"])==(5.9,5.9):
            assert r["metrics"]==before["exact_control"]["metrics"]
