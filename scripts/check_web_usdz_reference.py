"""Compare direct, referenced and sublayered WEB USDZ materials in OpenUSD."""

import sys
from hashlib import sha256
from pathlib import Path

from pxr import Usd, UsdGeom, UsdShade


def inspect(stage):
    meshes = [p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
    if not meshes:
        raise ValueError("No mesh prims in this stage")
    materials = [UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0] for p in meshes]
    return len(meshes), sum(bool(m) for m in materials), len({m.GetPath() for m in materials if m})


def compare(path):
    path = path.resolve(strict=True)
    print(sha256(path.read_bytes()).hexdigest(), Usd.GetVersion())
    native = Usd.Stage.Open(str(path))
    if not native.GetDefaultPrim():
        raise ValueError("Package has no default prim")
    print("default prim", native.GetDefaultPrim().GetPath())
    reference = Usd.Stage.CreateInMemory()
    placement = reference.DefinePrim("/Cell")
    if not placement.GetReferences().AddReference(str(path)):
        raise ValueError("Cannot author reference")
    control = Usd.Stage.CreateInMemory()
    control.GetRootLayer().subLayerPaths.append(str(path))
    print("stage / meshes / bound / distinct materials")
    for label, stage in (("direct", native), ("reference", reference), ("sublayer", control)):
        print(label, *inspect(stage))


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
