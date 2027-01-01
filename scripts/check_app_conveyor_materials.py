"""Replay Desktop conveyor material resolution in OpenUSD 26.11 without a solver."""

import sys
from hashlib import sha256
from pathlib import Path

from pxr import Usd, UsdPhysics, UsdShade

PACKAGES = {
    "71743d4d0c64f177150547e5ae8aa70db77585378cab1162daddc61398503ddc",
    "6474b2a491a185f2127bf10b6b262aa3505b73255ac18c4abced57470d5004cf",
}


def inspect(stage):
    data = UsdPhysics.UsdPhysicsLoadStageFromPrimRange(stage, ["/World"])
    shapes = data[UsdPhysics.ObjectType.MeshShape][1]
    assert (
        len(shapes) == 8 and len(data[UsdPhysics.ObjectType.RigidBodyMaterial][1]) == 8
    )
    resolved = {}
    for shape in shapes:
        assert shape.isValid and shape.collisionEnabled
        mesh = stage.GetPrimAtPath(shape.primPath)
        mat, _ = UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial("physics")
        assert mat and mat.GetPrim().GetName() == mesh.GetParent().GetName()
        api = UsdPhysics.MaterialAPI(mat.GetPrim())
        attrs = [
            api.GetStaticFrictionAttr(),
            api.GetDynamicFrictionAttr(),
            api.GetRestitutionAttr(),
        ]
        assert all(a.HasAuthoredValueOpinion() for a in attrs)
        assert [round(a.Get(), 6) for a in attrs] == [0.5, 0.5, 0.1]
        resolved[shape.primPath] = mat.GetPath()
        if shape.materials:
            assert list(shape.materials) == [mat.GetPath()]
    count = sum(bool(shape.materials) for shape in shapes)
    print("UsdShade", len(resolved), "MeshShapeDesc with materials", count)
    return resolved, count


def replay(path):
    if sha256(path.read_bytes()).hexdigest() not in PACKAGES:
        raise ValueError("Expected a conveyor USDZ from JOB-20261230-035132-000")
    print(path.name, Usd.GetVersion())
    for name in ("physics", "rigid_groups"):
        stage = Usd.Stage.Open(str(path.resolve()))
        stage.SetEditTarget(stage.GetSessionLayer())
        variants = stage.GetPrimAtPath("/World").GetVariantSet("Physics")
        if not variants.SetVariantSelection(name):
            raise ValueError(name)
        print(name)
        bindings, before = inspect(stage)
        for mesh_path in bindings:
            original = stage.GetPrimAtPath(mesh_path)
            assert original.IsInstanceProxy() and not original.HasAPI(
                UsdShade.MaterialBindingAPI
            )
            prototype = stage.GetPrimAtPath(
                "/Prototypes/P_" + mesh_path.GetParentPath().name + "/mesh"
            )
            UsdShade.MaterialBindingAPI.Apply(prototype)
        # No new material or binding relationship, only the schema on each mesh.
        after_bindings, after = inspect(stage)
        assert (before, after) == (0, 8)
        assert bindings == after_bindings
        assert all(stage.GetPrimAtPath(p).IsInstanceProxy() for p in bindings)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
