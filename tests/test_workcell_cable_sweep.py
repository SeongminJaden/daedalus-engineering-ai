import json
import numpy as np
import pytest

from scripts.workcell_cable_sweep import ROOT, START, SPEED, contacts, missed, scene


def test_edge_crossing_without_inside_vertices_and_reversal():
    tri=np.array([[[.4,.771,.08],[.4,.771,.09],[.4,.772,.09]]])
    span,=contacts(np.repeat(tri,2,axis=0),.085,.7701)
    assert span==pytest.approx([(.399-START)/SPEED,(.401-START)/SPEED])
    assert contacts(tri[:,::-1],.085,.7701)==[span]
    assert contacts(tri,.085,.773)==[]


def test_contact_between_frames_and_inclusive_sample():
    assert missed([[.001,.009],[.019,.02]],.02)==1
    assert missed([[.001,.009],[.019,.02]],.005)==0


def test_all_nominal_lanes_clear_with_contact_control():
    report=json.loads((ROOT/"workcell-web-400-cable-sweep.json").read_text())
    tri=scene(ROOT/"complex-workcell-001.glb",report["sha256"]["source"])
    for i in range(8):
        assert not contacts(tri,.103-i*.009,.7701)
        assert contacts(tri,.103-i*.009,.7699)


def test_isolated_control_matches_public_fixture():
    from scripts.isolate_cable_sweep import prepare
    payload,info=prepare()
    assert info["faces"]==6188
    assert payload==(ROOT/"cable-sweep-001.glb").read_bytes()


def test_section_registration_and_matched_source():
    import trimesh
    from scripts.compare_cable_simulation import profile
    mesh=trimesh.load_scene(ROOT/"cable-sweep-001.glb",process=False).to_mesh()
    data=json.loads((ROOT/"cable-web-617.json").read_bytes())
    result=profile(mesh)
    assert result["sweeps"]==data["source"]["sweeps"]
    assert [bool(s["intervals_s"]) for s in result["sweeps"]]==[True,False,False]
    with pytest.raises(ValueError,match="registration"):
        profile(mesh.apply_translation([0,.001,0]))
