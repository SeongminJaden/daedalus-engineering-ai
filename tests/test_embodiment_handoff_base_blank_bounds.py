import hashlib
import math

import numpy as np
import pytest

from projects.manipulator import embodiment_handoff_base_blank_bounds as study

# Deliberately asymmetric test inputs in mm; these are not process tolerances.
BOUNDS = dict(length_x=[149.,152.],height_y=[149.,151.5],width_z=[89.5,91.],wall=[4.8,5.3])
NOMINAL = dict(length_x=150.,height_y=150.,width_z=90.,wall=5.)


def test_step_readback_each_corner_and_source_lineage(tmp_path):
    folder = tmp_path/"parts"
    receipt = study.export(folder,BOUNDS)
    assert receipt["parent_assembly_sha256"]==study.blank.DESIGN
    assert receipt["source_manifest_sha256"]==study.sha(study.blank.OUTPUT/"manifest.json")
    assert receipt["source_step_sha256"]==study.sha(study.blank.OUTPUT/"base-column.step")
    for label,row in receipt["variants"].items():
        d = NOMINAL if label=="nominal" else {k:v[int(label=="max")] for k,v in BOUNDS.items()}
        assert row["dimensions_mm"]==d
        x,y,z,t = [d[key] for key in study.AXES]
        area = 2*t*(y+z-2*t)
        assert row["readback"]["volume_m3"]==pytest.approx(x*area/1e9)
        assert row["readback"]["volume_implied_mass_kg"]==pytest.approx(2700*x*area/1e9)
        assert list(row["measured_walls_mm"].values())==pytest.approx([t]*4)
        np.testing.assert_allclose(row["readback"]["bounds_m"],np.array([[0,-y/2,-z/2],[x,y/2,z/2]])/1000,atol=1e-12)
        assert hashlib.sha256((folder/row["step_file"]).read_bytes()).hexdigest()==row["step_sha256"]
    with pytest.raises(FileExistsError):
        study.export(folder,BOUNDS)
    with pytest.raises(ValueError,match="read-only"):
        study.export(study.blank.OUTPUT,BOUNDS)


@pytest.mark.parametrize("bounds",[
    {**BOUNDS,"height_y":[149.,149.9]},
    {**BOUNDS,"wall":[5.,4.]},
    {**BOUNDS,"width_z":[8.,91.]}, # Contradictory at max wall even though all-max corner is open.
    {**BOUNDS,"wall":[0.,5.]},
    {**BOUNDS,"length_x":[149.,math.inf]},
    {k:v for k,v in BOUNDS.items() if k!="wall"},
])
def test_invalid_interval_fails_before_writing(tmp_path,bounds):
    path=tmp_path/"invalid"
    with pytest.raises(ValueError):
        study.export(path,bounds)
    assert not path.exists()


def test_all_dimensions_can_be_fixed():
    result = study.variants(NOMINAL,{k:[v,v] for k,v in NOMINAL.items()})
    assert all(d==NOMINAL for d in result.values())
