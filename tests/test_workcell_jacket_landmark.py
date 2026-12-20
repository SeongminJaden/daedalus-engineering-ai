from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.workcell_cable_codes import NAMES
from scripts.workcell_jacket_landmark import study
from scripts.workcell_jacket_windows import ROOT


def test_exhaustive_landmark_placement(tmp_path):
    report = study(tmp_path/"fixtures.zip")
    saved = json.loads((ROOT/"workcell-jacket-landmark-v1.json").read_bytes())
    assert saved == json.loads(json.dumps(report))
    assert (tmp_path/"fixtures.zip").read_bytes() == (ROOT/"jacket-landmark-controls.zip").read_bytes()
    baseline, *marked = report["cases"]
    assert baseline["minimum_width"] is None
    assert [r["minimum_width"] for r in marked] == [7,5,3,4,4,3,5,7]
    for row in marked:
        for trial in row["scores"]:
            assert (trial["unambiguous"]==trial["views"]) == (trial["width"]>=row["minimum_width"])


def test_pair_differs_only_on_one_strand():
    report = json.loads((ROOT/"workcell-jacket-landmark-v1.json").read_bytes())
    scenes = []
    with ZipFile(ROOT/"jacket-landmark-controls.zip") as archive:
        for row in report["cases"]:
            if "fixture" not in row:
                continue
            f = row["fixture"]
            data = archive.read(f["name"])
            assert sha256(data).hexdigest()==f["sha256"] and f["rays"]==936
            scenes.append(trimesh.load_scene(BytesIO(data), file_type="glb", process=False))
    for i,name in enumerate(NAMES):
        a,b = [s.geometry[name] for s in scenes]
        np.testing.assert_array_equal(a.vertices,b.vertices)
        np.testing.assert_array_equal(a.faces,b.faces)
        assert np.array_equal(a.visual.vertex_colors,b.visual.vertex_colors)==(i!=2)
