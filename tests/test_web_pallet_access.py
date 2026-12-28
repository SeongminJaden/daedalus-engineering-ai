import io

import numpy as np
import pytest
import trimesh

from scripts import web_pallet_access as pallet


def test_swept_access_and_contact_control():
    blob = pallet.build()
    for lift, margin in [(0, 24), (24, 0), (25, -1), (-26, -2)]:
        assert pallet.measure(blob, lift) == pytest.approx([margin]*2, abs=1e-4)


def test_wrap_label_and_package_roster():
    blob = pallet.build()
    assert blob == pallet.build()
    s = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    assert sum(n.startswith("carton-") for n in s.graph.nodes_geometry) == 18
    assert sum(n.startswith("label-") for n in s.graph.nodes_geometry) == 9
    film = s.geometry["film"].visual.material
    assert film.alphaMode == "BLEND" and film.baseColorFactor[3] == 36
    image = np.asarray(s.geometry["label"].visual.material.baseColorTexture)
    assert image.shape[:2] == (192,512)
    assert np.count_nonzero(np.diff(image[80,:,0]>128)) == 26
    # Frontal linear-light contrast through one film face, before illumination.
    stripe = image[80,:,0]/255.
    def transitions(alpha):
        red = (1-alpha)*stripe + alpha*((170/255.+.055)/1.055)**2.4
        return np.count_nonzero(np.diff(red > .5))
    assert transitions(film.baseColorFactor[3]/255.) == 26
    assert transitions(1.) == 0
