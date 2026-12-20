import json
import math
import pytest
from projects.manipulator import embodiment_wall_mass as s


def test_mass_inversion_and_grid_replay():
    d=s.study()
    assert d==json.loads((s.ref.ROOT/"embodiment-wall-mass-v1.json").read_bytes())
    assert d["maximum_actual_wall_mass_kg"]<=.79<d["next_actual_wall_mass_kg"]
    assert d["next_actual_wall_mm"]==math.nextafter(d["maximum_actual_wall_mm"],math.inf)
    mass_per_area=d["length_m"]*d["density_kg_m3"]
    area_mm2=.79e6/mass_per_area
    analytic=area_mm2/(180+math.sqrt(180**2-4*area_mm2))
    assert d["maximum_actual_wall_mm"]==pytest.approx(analytic,abs=1e-12,rel=0)
    for key,wall in (("zero_tolerance_grid",5.98),("toleranced_grid",5.96)):
        grid=d[key]
        passing,failing=grid["selected"],grid["next_thicker_or_first_candidate"]
        assert passing["nominal_mm"]==wall and failing["index"]==passing["index"]+1
        assert passing["maximum_mass_kg"]<=.79<failing["maximum_mass_kg"]
        actual=passing["actual_upper_mm"]
        assert passing["maximum_mass_kg"]==pytest.approx(2*actual*(180-2*actual)*1e-6*mass_per_area,rel=1e-14)


def test_infeasible_coarse_grid_open_geometry_and_inputs():
    assert s.study(grid_mm=10.)["toleranced_grid"]["selected"] is None
    assert s.study(wall_tolerance_mm=20.)["toleranced_grid"]["next_thicker_or_first_candidate"]["status"]=="invalid_geometry"
    generous=s.study(mass_cap_kg=10.,grid_mm=1.,wall_tolerance_mm=0.)
    assert generous["toleranced_grid"]["selected"]["nominal_mm"]==39.
    assert generous["next_actual_wall_mass_kg"] is None
    for bad in ({"mass_cap_kg":0},{"grid_mm":math.inf},{"wall_tolerance_mm":-.01}):
        with pytest.raises(ValueError):
            s.study(**bad)
