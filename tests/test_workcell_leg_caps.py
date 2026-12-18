from io import BytesIO
from zipfile import ZipFile

import pytest
import trimesh

from scripts.workcell_leg_caps import audit, control, package


def load(blob):
    return trimesh.load_scene(BytesIO(blob), file_type="glb", process=False, merge_primitives=True)


def test_cap_control_changes_ownership_only(tmp_path):
    output = tmp_path/"fixture.zip"
    package(output)
    with ZipFile(output) as archive:
        a, b = [load(archive.read(name+".glb")) for name in ("intact", "reassigned")]
    def faces(scene):
        return sorted(tuple(t.ravel()) for t in scene.to_mesh().triangles)
    assert faces(a)==faces(b)
    assert all(r["moved_fraction"]==1 for r in audit(a).values())
    changed = audit(b)
    cap = changed.pop("leg-1-1")
    assert cap["moved_fraction"]==0
    assert cap["stationary_mm2"]==pytest.approx(3600, abs=.01)
    assert {r["owner"] for r in cap["faces"]}=={"bench"}
    assert all(r["moved_fraction"]==1 for r in changed.values())
    with pytest.raises(FileExistsError):
        package(output)


def test_deleted_surface_and_missing_part_are_distinct():
    scene = load(control())
    leg = scene.geometry["leg-0-1"]
    leg.update_faces(leg.face_normals[:, 1]<.99)
    assert audit(scene)["leg-0-1"]["moved_fraction"] is None
    scene.delete_geometry("leg-0-1")
    with pytest.raises(ValueError, match="support"):
        audit(scene)
