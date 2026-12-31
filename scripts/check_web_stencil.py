"""Run beside the GLB and USDZ with Python, NumPy, Pillow and Apple usdrecord."""

import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

source = Path("stencil-001.glb").read_bytes()
target = Path("stencil-001.usdz")
assert (
    hashlib.sha256(source).hexdigest()
    == "b145b7b181ef528b3d66b3e92b8d90117789a5c9e8957f102f424492e2754af5"
)
assert (
    hashlib.sha256(target.read_bytes()).hexdigest()
    == "ccd44d950487c717e835331f3221aacd7b2d8d0ffef13871e31d5ef74f652920"
)
(length,) = struct.unpack_from("<I", source, 12)
doc = json.loads(source[20 : 20 + length])
prim = next(m for m in doc["meshes"] if m["name"] == "vertex")["primitives"][0]
mat = doc["materials"][prim["material"]]
acc = doc["accessors"][prim["attributes"]["COLOR_0"]]
base = (
    28
    + length
    + doc["bufferViews"][acc["bufferView"]]["byteOffset"]
    + acc.get("byteOffset", 0)
)
alpha = np.frombuffer(source, np.uint8, 16, base).reshape(4, 4)[:, 3] / 255
assert list(alpha) == [0, 1, 1, 0] and mat["alphaMode"] == "MASK"
u = (np.arange(320) + 0.5) / 320
expected = ((1 - u) * alpha[0] + u * alpha[1]) * mat["pbrMetallicRoughness"][
    "baseColorFactor"
][3] < mat["alphaCutoff"]
print("Expected open columns", expected.sum())
camera = """#usda 1.0
def Camera "Probe" {
 token projection = "orthographic"
 float horizontalAperture = 1
 float verticalAperture = 1
 float2 clippingRange = (0.01,10)
 double3 xformOp:translate = (0,0,1)
 uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
override = """over "Root" {
 over "Scenes" {
  over "Scene" {
   over "Object" {
    over "vertex" {
     over "Geometry" {
      float[] primvars:displayOpacity = [0,1,1,0] (
       interpolation = "vertex"
      )
     }
    }
   }
  }
 }
}
over "Materials" {
 over "Material_41" {
  def Shader "Alpha" {
   uniform token info:id = "UsdPrimvarReader_float"
   string inputs:varname = "displayOpacity"
   float outputs:result
  }
  over "PreviewSurface" {
   float inputs:opacity.connect = </Materials/Material_41/Alpha.outputs:result>
   float inputs:opacityThreshold = 0.5
  }
 }
}
"""
frames = []
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "camera.usda"
    for add in ["", override]:
        p.write_text(camera + add)
        out = p.with_suffix(".png")
        subprocess.run(
            [
                "usdrecord",
                "--sessionLayer",
                str(p),
                "--camera",
                "Probe",
                "--imageWidth",
                "400",
                str(target),
                str(out),
            ],
            check=True,
            timeout=15,
        )
        a = np.array(Image.open(out).convert("RGB"))
        frames.append(a)
        blue = a[:, :, 2].astype(int) > a[:, :, 0] + 30.0
        for y in [80, 200, 320]:
            print(
                "local override",
                bool(add),
                "row",
                y,
                "blue columns",
                blue[y, 40:360].sum(),
                "wrong pixels",
                np.sum(blue[y - 46 : y + 46, 42:358] != expected[2:-2]),
            )
with open("stencil-check.png", "xb") as f:
    Image.fromarray(np.hstack(frames)).save(f, format="PNG")
