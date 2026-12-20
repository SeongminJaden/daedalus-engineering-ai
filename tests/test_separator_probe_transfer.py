import json

import pytest
import trimesh

from scripts.separator_probe_transfer import DATA, COUNT, control, jackets, layouts, study


def test_frozen_plans_do_not_follow_the_displacement():
    r=study()
    assert r==json.loads((DATA/"separator-probe-transfer-v1.json").read_bytes())
    assert set(layouts())=={"uniform","control","web-400"}
    assert all(len(set(xs))==COUNT for xs in layouts().values())
    assert len({v["sha256"] for v in r["rows"]})==101
    assert all(v["center_mm"]!=610 for v in r["rows"])
    assert r["misses"]=={"uniform":73,"web-400":75,"control":68}


def test_full_sections_reproduce_cached_background():
    refs=jackets((DATA/"jacket-separator-001.glb").read_bytes())
    rows=json.loads((DATA/"separator-probe-transfer-v1.json").read_bytes())["rows"]
    for row in rows[::25]:
        meshes=jackets(control(row["center_mm"]/1000))
        for key,xs in layouts().items():
            peak=max(abs(trimesh.intersections.mesh_plane(m,[1,0,0],[x,0,0])[:,:,2]
                         -refs[name].bounds[:,2].mean()).max()*2000
                     for name,m in meshes.items() for x in xs)
            assert peak==pytest.approx(row["measured_mm"][key],abs=1e-8)
