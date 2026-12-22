import json
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_composite as model


def test_exact_cuboid_quadrature_against_com_tensor_and_archive_mass():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-v1.json"
    data = model.study()
    assert data == json.loads(path.read_text()) and len(data["candidates"]) == 3
    nodes = np.array(list(product((-1,1),repeat=3)))/(2*np.sqrt(3))
    for candidate in data["candidates"]:
        for case in candidate["cases"].values():
            p = case["components"]
            assert len([k for k in p if k["name"].endswith("hardware") and k["mass_kg"]==.003])==4
            coords = np.vstack([np.asarray(k["center_m"])+nodes*k["dimensions_m"] for k in p])
            weights = np.repeat([k["mass_kg"]/8 for k in p],8)
            assert weights.sum() == pytest.approx(case["expected_mass_kg"],abs=1e-12)
            com = np.average(coords,axis=0,weights=weights)
            np.testing.assert_allclose(com,case["center_of_mass_m"],atol=1e-15)
            xyz = coords-com
            second = (xyz.T*weights)@xyz
            tensor = np.trace(second)*np.eye(3)-second
            np.testing.assert_allclose(tensor,case["inertia_com_kg_m2"],atol=1e-17)
            principal = np.linalg.eigvalsh(tensor)
            assert principal[0]>0 and principal[2]<principal[:2].sum()
            np.testing.assert_allclose(principal,case["principal_moments_kg_m2"])


def test_solid_volumes_are_disjoint():
    from itertools import combinations

    for row in model.study()["candidates"]:
        for case in row["cases"].values():
            solids = [p for p in case["components"] if min(p["dimensions_m"]) > 0]
            assert len(solids) == 15
            for a, b in combinations(solids, 2):
                reach = (np.array(a["dimensions_m"]) + b["dimensions_m"]) / 2
                separation = abs(np.array(a["center_m"]) - b["center_m"])
                assert min(reach - separation) < 1e-12, (a["name"], b["name"])
