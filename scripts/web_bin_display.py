"""Paired warehouse bin labels, one unlit display and one printed control."""
import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    modules = cv2.QRCodeEncoder_create().encode("BIN-17")
    image = Image.fromarray(np.pad(modules, 2, constant_values=255)).convert("RGB")
    image = image.resize((232, 232), Image.Resampling.NEAREST)
    scene = trimesh.Scene()
    for name, x in [("display", -0.04), ("print", 0.04)]:
        part = trimesh.Trimesh(
            np.array([[-1,-1,0], [1,-1,0], [1,1,0], [-1,1,0]]) * 0.029 + [x,0,0],
            [[0,1,2], [0,2,3]], process=False)
        part.visual = trimesh.visual.TextureVisuals(
            uv=[[0,0], [1,0], [1,1], [0,1]],
            material=trimesh.visual.material.PBRMaterial(name=name, baseColorTexture=image))
        scene.add_geometry(part, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["extensionsUsed"] = ["KHR_materials_unlit"]
    for mat in doc["materials"]:
        if mat["name"] == "display":
            mat["extensions"] = {"KHR_materials_unlit": {}}
        else:
            mat["pbrMetallicRoughness"]["metallicFactor"] = 0
    return encode(doc, data)


def decode(png):
    pixels = np.asarray(Image.open(io.BytesIO(png)).convert("L"))
    return cv2.QRCodeDetector().detectAndDecode(pixels)[0]


def check_labels(stage):
    """Check this fixture's positions and directly connected preview textures."""
    from pxr import Ar, UsdGeom, UsdShade

    scale = 1000 * UsdGeom.GetStageMetersPerUnit(stage)
    transforms = UsdGeom.XformCache()
    missing = {-40, 40}
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        transform = transforms.GetLocalToWorldTransform(prim)
        points = UsdGeom.Mesh(prim).GetPointsAttr().Get()
        world = np.array([transform.Transform(p) for p in points]) * scale
        bounds = np.array([world.min(axis=0), world.max(axis=0)])
        x = round(bounds[:, 0].mean())
        np.testing.assert_allclose(bounds, [[x-29, -29, 0], [x+29, 29, 0]], atol=0.01)
        if x not in missing:
            raise ValueError(f"Unexpected or duplicate label at {x} mm")
        material, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
        if not material:
            raise ValueError(f"No material at {x} mm")
        shader, *_ = material.ComputeSurfaceSource()
        for channel in ("diffuseColor", "emissiveColor"):
            color = shader.GetInput(channel)
            source = color.GetConnectedSource() if color else None
            if not source or source[1] != "rgb":
                continue
            file = source[0].GetInput("file")
            if file and file.Get() and file.Get().resolvedPath:
                asset = Ar.GetResolver().OpenAsset(Ar.ResolvedPath(file.Get().resolvedPath))
                if asset and decode(asset.GetBuffer()) == "BIN-17":
                    print(x, "mm", channel, "BIN-17")
                    missing.remove(x)
                    break
        else:
            raise ValueError(f"No readable direct QR binding at {x} mm")
    if missing:
        raise ValueError(f"Missing label centres (mm): {sorted(missing)}")


if __name__ == "__main__":
    raw = build()
    doc, data = parse(raw)
    modes = {}
    for mesh in doc["meshes"]:
        prim, = mesh["primitives"]
        mat = doc["materials"][prim["material"]]
        tex = doc["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
        view = doc["bufferViews"][doc["images"][tex["source"]]["bufferView"]]
        start = view.get("byteOffset", 0)
        assert decode(data[start:start + view["byteLength"]]) == "BIN-17"
        modes[mesh["name"]] = "KHR_materials_unlit" in mat.get("extensions", {})
    assert modes == {"display": True, "print": False}
    path = Path("artifacts/beta/bin-display-001/bin-display-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw

    # Inspect only this fixture's saved conversion using the local USD tools.
    archive = path.with_suffix(".usdz")
    if archive.exists():
        from pxr import Usd

        check_labels(Usd.Stage.Open(str(archive)))
