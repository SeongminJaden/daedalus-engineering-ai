"""Replay the die spotlight or gripper label check on an archived WEB export."""

import argparse
import json
import struct
from hashlib import sha256
from math import degrees, hypot, radians, tan
from pathlib import Path
from zipfile import ZipFile

from pxr import Usd, UsdGeom, UsdLux


def spotlight(doc, stage, meshes):
    key = "KHR_lights_punctual"
    lamp = doc["nodes"][4]
    light = doc["extensions"][key]["lights"][lamp["extensions"][key]["light"]]
    height = lamp["translation"][2] - 0.01
    inner, outer = [
        height * tan(light["spot"][a + "ConeAngle"]) for a in ("inner", "outer")
    ]
    print("Cone radii (mm)", inner * 1000, outer * 1000)
    print("Cameras", sum(p.IsA(UsdGeom.Camera) for p in stage.Traverse()))
    print(
        "Lights",
        [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdLux.LightAPI)],
    )
    for prim, matrix in meshes:
        vertices = map(matrix.Transform, UsdGeom.Mesh(prim).GetPointsAttr().Get())
        radii = [hypot(x, y) for x, y, z in vertices if z > 0]
        print(
            prim.GetParent().GetName(),
            "inside / total / outside",
            sum(r < inner for r in radii),
            len(radii),
            sum(r > outer for r in radii),
        )

    # Test the outer cone geometry only. No photometric conversion is implied.
    mount = next(p for p in stage.Traverse() if p.GetName() == lamp["name"])
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        probe = UsdLux.SphereLight.Define(
            stage, mount.GetPath().AppendChild("ConeProbe")
        )
        probe.CreateTreatAsPointAttr(True)
        shaping = UsdLux.ShapingAPI.Apply(probe.GetPrim())
        shaping.CreateShapingConeAngleAttr(degrees(light["spot"]["outerConeAngle"]))
        slope = tan(radians(shaping.GetShapingConeAngleAttr().Get()))
        world = UsdGeom.XformCache().GetLocalToWorldTransform(probe.GetPrim())
        for prim, matrix in meshes:
            local = matrix * world.GetInverse()
            points = UsdGeom.Mesh(prim).GetPointsAttr().Get()
            hits = sum(
                z < 0 and hypot(x, y) < -z * slope
                for x, y, z in map(local.Transform, points)
            )
            name = prim.GetParent().GetName()
            print(name, "local cone probe", hits, "of", len(points))
            assert hits == (512 if name == "station_0" else 0)


def labels(doc, stage, meshes, path):
    def key(position):
        return tuple(round(x * 1000) for x in position)

    names = {key(n["matrix"][12:15]): n["name"] for n in doc["nodes"]}
    with ZipFile(path) as archive:
        layers = [archive.read(n) for n in archive.namelist() if n.endswith(".usda")]
    stage.SetEditTarget(stage.GetSessionLayer())
    for prim, matrix in meshes:
        parent = prim.GetParent()
        name = names.pop(key(matrix.ExtractTranslation()))
        pad = min(
            (
                matrix.Transform(v)[0] * 1000
                for v in UsdGeom.Mesh(prim).GetPointsAttr().Get()
            ),
            key=abs,
        )
        print(
            name,
            parent.GetName(),
            repr(parent.GetDisplayName()),
            "pad X (mm)",
            pad,
            "UTF8 in USDA",
            any(name.encode() in layer for layer in layers),
        )
        if parent.GetName() != name:
            parent.SetDisplayName(name)
            assert parent.GetDisplayName() == name
            assert UsdGeom.XformCache().GetLocalToWorldTransform(prim) == matrix
    assert not names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("usdz", type=Path)
    args = parser.parse_args()
    raw = args.glb.read_bytes()
    digest = sha256(raw).hexdigest()
    die = "ae8fa8bdea37b3d0e8359565a02362346009265c7ab11229698bd6029edfcfd3"
    jaws = "ef6bb760214dbf3b0a22b8da5b359cd2ddfd23f61c1661529decc63c2fa8e18e"
    if digest not in (die, jaws):
        parser.error("Expected the original die-light-001 or jaw-labels-001 GLB")
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    expected = (
        "b90ef360f6506786e019c6bfd9a401bafb6111789a95163a64524010f8bc4bf6"
        if digest == die
        else "67f52cb0a3e06bd45b865b43cc20574f7e78200e540dc03b73982d7e6b1cd1ab"
    )
    if sha256(args.usdz.read_bytes()).hexdigest() != expected:
        parser.error("Expected the matching archived USDZ")
    stage = Usd.Stage.Open(str(args.usdz.resolve()))
    cache = UsdGeom.XformCache()
    meshes = [
        (p, cache.GetLocalToWorldTransform(p))
        for p in stage.Traverse()
        if p.IsA(UsdGeom.Mesh)
    ]
    if len(meshes) != 4 or UsdGeom.GetStageMetersPerUnit(stage) != 1:
        parser.error("Expected four meshes in a metre-scale stage")
    if digest == die:
        spotlight(doc, stage, meshes)
    else:
        labels(doc, stage, meshes, args.usdz)


if __name__ == "__main__":
    main()
