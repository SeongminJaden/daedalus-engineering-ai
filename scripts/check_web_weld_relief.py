"""Compare the signs of two orthogonal weld slopes in the archived Storm replay."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

SOURCE = 'f5d902a0d1c8cf8bc5c51b8c3dea0c3fda009319947cd9897008b3bbed5b7753'
OUTPUT = 'e49e1467cda2dd12de7826de94a8ae40ffd20e6ac377044fbaa8ecf1aff9f79b'
FLIP = '''
over "Materials" {
    over "Material_36" {
        over "Texture_37_normal" {
            float4 inputs:scale = (2,-2,2,1)
            float4 inputs:bias = (-1,1,-1,0)
        }
    }
}
'''


def source_check(raw):
    end = 20 + int.from_bytes(raw[12:16], 'little')
    doc = json.loads(raw[20:end])
    data = raw[end+8:]

    def block(index):
        view = doc['bufferViews'][index]
        start = view.get('byteOffset', 0)
        return data[start:start+view['byteLength']]

    prim = next(m['primitives'][0] for m in doc['meshes'] if m['name'] == 'paint')
    attrs = prim['attributes']
    for name, dims in [('POSITION', 3), ('TEXCOORD_0', 2)]:
        acc = doc['accessors'][attrs[name]]
        arr = np.frombuffer(block(acc['bufferView']), '<f4').reshape(-1, dims)
        if dims == 3:
            expected = arr[:, :2] / [.256, -.128] + .5
        else:
            np.testing.assert_allclose(arr, expected, atol=1e-6)
    texture = doc['materials'][prim['material']]['normalTexture']['index']
    image = doc['images'][doc['textures'][texture]['source']]
    rgb = np.asarray(Image.open(io.BytesIO(block(image['bufferView']))), float)
    x = 112 + 160*np.arange(6)
    # Positive U is +X, positive V is -Y. Both pairs point into the depression.
    if not (np.all(rgb[89, x, 1] > 127.5) and np.all(rgb[102, x, 1] < 127.5)
            and np.all(rgb[96, x-7, 0] > 127.5) and np.all(rgb[96, x+6, 0] < 127.5)):
        raise ValueError('Unexpected source slopes')


def replay(source, archive, out):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE or hashlib.sha256(archive.read_bytes()).hexdigest() != OUTPUT:
        raise ValueError('Expected the pinned weld-flange-001 pair')
    source_check(raw)
    out.mkdir(exist_ok=False)
    for label, edit in [('original', ''), ('invert-green', FLIP)]:
        for axis in 'XY':
            frames = []
            for angle in (60, -60):
                layer = out / f'{label}-{axis}{angle}.usda'
                layer.write_text(f'''#usda 1.0
def Camera "Probe" {{
    token projection = "orthographic"
    float horizontalAperture = 2.56
    float verticalAperture = 1.28
    float2 clippingRange = (0.01, 10)
    float xformOp:rotate{axis} = {angle}
    double3 xformOp:translate = (0, 0, 1)
    uniform token[] xformOpOrder = ["xformOp:rotate{axis}", "xformOp:translate"]
}}
''' + edit)
                png = layer.with_suffix('.png')
                subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', str(layer),
                                '--camera', '/Probe', '-w', '1024', str(archive), str(png)],
                               timeout=20, check=True)
                with Image.open(png) as frame:
                    frames.append(np.asarray(frame.convert('RGB'), float).mean(2))
            delta = frames[0] - frames[1]
            for row in (96, 32):
                x = 112 + 160*np.arange(6)
                if axis == 'X':
                    y = 128 + row//2
                    values = delta[y-4, x] - delta[y+3, x]
                else:
                    x = 256 + x//2
                    values = delta[row, x-4] - delta[row, x+3]
                print(label, axis, row, values.round(2))


if __name__ == '__main__':
    replay(*map(Path, sys.argv[1:]))
