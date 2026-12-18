from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.workcell_cable_codes import DOCS, NAMES, codes, control, score


def test_control_changes_color_information_only():
    scenes = [trimesh.load_scene(BytesIO(control(flag)), file_type="glb", process=False)
              for flag in (False, True)]
    for name in NAMES:
        a,b = [s.geometry[name] for s in scenes]
        np.testing.assert_array_equal(a.faces, b.faces)
        np.testing.assert_array_equal(a.vertices, b.vertices)
    ref = codes(control(False))
    assert score(ref, ref)["best_correct"] == 8
    assert score(ref, codes(control(True)))["best_correct"] == 4


def test_lookup_ceiling_by_exhaustive_relabelling():
    archive = json.loads((DOCS/"workcell-web-400-jacket-codes.json").read_text())["cases"]
    with ZipFile(DOCS/"jacket-controls.zip") as z:
        for key in ("alternating","grouped"):
            blob = z.read(key+".glb")
            assert sha256(blob).hexdigest() == archive[key]["sha256"]
            assert codes(blob) == archive[key]["codes"]
    for case in archive.values():
        def rgb(row, name):
            return tuple(row["codes"][name]["rgb"])
        palette = {rgb(archive["source"], name) for name in NAMES}
        keys = sorted({rgb(case, name) for name in NAMES})
        assert len(keys)==2
        best = 0
        for labels in product(palette, repeat=len(keys)):
            table = dict(zip(keys, labels))
            best = max(best, sum(table[rgb(case, n)] == rgb(archive["source"], n) for n in NAMES))
        assert best == case["lookup"]["best_correct"]


def test_reject_spatial_swap_and_nonuniform_code():
    scene = trimesh.load_scene(BytesIO(control(False)), file_type="glb", process=False)
    jacket = scene.geometry["cable-0"]
    jacket.visual.vertex_colors[0] = [0,0,0,255]
    with pytest.raises(ValueError, match="uniform"):
        codes(scene.export(file_type="glb"))
    jacket.apply_translation([0,0,-.009])
    with pytest.raises(ValueError, match="position"):
        codes(scene.export(file_type="glb"))
