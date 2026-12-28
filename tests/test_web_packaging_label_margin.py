import itertools
import numpy as np
import pytest
from scripts import web_packaging_label_margin as study


def test_margin_boundary_tie_and_interior_cube():
    palette=np.array([[1.,0.,0.],[0.,1.,0.],[1.,1.,0.]])
    x=np.array([.01,.96,.06])
    radius,rival=study.margin(x,palette,1)
    assert radius>0
    y=x+radius*np.sign(palette[rival]-palette[1])
    assert np.linalg.norm(y-palette[rival])==pytest.approx(np.linalg.norm(y-palette[1]))
    for signs in itertools.product((-1,1),repeat=3):
        interior=x+.99*radius*np.array(signs)
        assert np.argmin(np.linalg.norm(palette-interior,axis=1))==1
    assert study.margin(palette[0],palette,1)[0]<0


def test_archive_every_texel_and_distinct_material_indices():
    if not (study.DATA / study.RETURN[0]).is_file():
        pytest.skip("Requires the private WEB 392 export")
    d=study.report()
    assert len(d["materials"])==7 and d["texels"]==271068
    assert [r["material_index"] for r in d["materials"]]==list(range(7))
    assert all(len(r["unique_rgb"])==1 for r in d["materials"])
    assert d["worst"]["minimum_linear_rgb_linf_margin"]==pytest.approx(.49555104856)
    assert all(r["minimum_linear_rgb_linf_margin"]>0 for r in d["materials"])
