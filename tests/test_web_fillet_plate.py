from io import BytesIO

import numpy as np
import pytest
import trimesh

from scripts.web_fillet_plate import measure, radial_error, source


def test_midpoint_loss_despite_exact_endpoints():
    chord = 6*np.array([[[1, 0], [np.sqrt(3)/2, .5]]])
    assert radial_error(chord, 6) == pytest.approx(6*(1-np.cos(np.pi/12)))


def test_cad_profile():
    pytest.importorskip("build123d")
    mesh = trimesh.load_scene(BytesIO(source()), file_type="glb", process=False).to_mesh()
    assert mesh.is_volume and mesh.euler_number == -2
    assert np.all(measure(mesh) < 1)
    with pytest.raises(ValueError, match="Missing section"):
        measure(mesh.apply_translation([.1, 0, 0]))
