from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.workcell_jacket_placement import ROOT, study


def test_placement_matches_archived_controls(tmp_path):
    fixture = tmp_path/"candidate.glb"
    data = study(fixture)
    assert data==json.loads((ROOT/"workcell-jacket-placement-v1.json").read_bytes())
    assert fixture.read_bytes()==(ROOT/"jacket-spaced.glb").read_bytes()
    assert data["ties"]==[[2,4],[3,5]] and data["selected"]==[2,4]
    assert data["rays"]==936
    old = json.loads((ROOT/"workcell-jacket-confusion-v1.json").read_bytes())
    for case,prior in zip(data["cases"],old["placements"],strict=True):
        assert case["indices"]==prior["indices"]
        assert case["width_five_code_pass"]==((prior["minimum_width"] or 9)<=5)
    source = next(c for c in data["cases"] if c["indices"]==data["original"])
    ref = json.loads((ROOT/"workcell-jacket-relative-v1.json").read_bytes())
    for entry,(count,total) in zip(ref["cases"],source["resolved_and_total"],strict=True):
        assert count==next(r["continuous"] for r in entry["results"] if r["radius_mm"]==2.26)
        assert total==entry["views"]


def test_unchanged_geometry_and_palette():
    scenes = [trimesh.load_scene(BytesIO((ROOT/f).read_bytes()),file_type="glb",process=False)
              for f in ("jacket-pair.glb","jacket-spaced.glb")]
    colors = []
    for scene in scenes:
        colors.append([tuple(scene.geometry[f"cable-{i}"].visual.vertex_colors[0]) for i in range(8)])
    for i in range(8):
        a,b = [s.geometry[f"cable-{i}"] for s in scenes]
        np.testing.assert_array_equal(a.vertices,b.vertices)
        np.testing.assert_array_equal(a.faces,b.faces)
    assert set(colors[0])==set(colors[1])
    a,b,c,d = colors[0][0],colors[0][6],colors[0][1],colors[0][2]
    assert colors[1]==[a,b,c,a,d,a,b,a]
