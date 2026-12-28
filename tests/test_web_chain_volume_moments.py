import numpy as np
import pytest
import trimesh
from scripts import web_chain_volume_moments as study


@pytest.mark.parametrize("axis",[0,1,2])
def test_translated_anisotropic_box(axis):
    dims=np.array([2.,3.,7.])
    box=trimesh.creation.box(extents=dims/1000)
    offset=np.array([.2,.01,-.7])
    box.apply_translation(offset)
    observed=study.moments(box,axis)
    assert observed["volume_mm3"]==pytest.approx(42)
    np.testing.assert_allclose(observed["centroid_mm"],offset*1000)
    assert observed["squared_radius_of_gyration_mm2"]==pytest.approx(sum(np.delete(dims,axis)**2)/12)


def test_open_mesh_and_changed_file_fail_closed(tmp_path):
    box=trimesh.creation.box()
    box.update_faces(range(len(box.faces)-1))
    with pytest.raises(ValueError):
        study.moments(box,2)
    p=tmp_path/"bad.glb"
    p.write_bytes(b"bad")
    with pytest.raises(ValueError,match="digest"):
        study.report(source=p)
