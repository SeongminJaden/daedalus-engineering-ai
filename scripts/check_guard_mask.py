"""Replay a single pinned USDZ and restore just the missing alpha factor."""
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from scripts.web_guard_mask import build, readout


def check(archive, folder):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != 'f6eb70db95a5967f91bebbb1c4562a45645f4ebb2fe2556e2bc7e9c06fcfbd89':
        raise ValueError('Inspect mesh and shader bindings before using another archive')
    folder.mkdir(exist_ok=False)
    camera = '''#usda 1.0
def Camera "Probe" {
    token projection = "orthographic"
    float horizontalAperture = 3.2
    float verticalAperture = 1.6
    float2 clippingRange = (0.01, 10)
    double3 xformOp:translate = (0, 0, 1)
    uniform token[] xformOpOrder = ["xformOp:translate"]
}
'''
    override = '''over "Materials" {
    over "Material_42" {
        over "Texture_36_diffuse" {
            float4 inputs:scale = (1, 1, 1, 0.7)
        }
    }
}
'''
    print('Expected from GLB', readout(build()))
    frames = []
    for name, layer in [('delivery', camera), ('restored', camera+override)]:
        path = folder / (name+'.usda')
        path.write_text(layer)
        frame = folder / (name+'.png')
        subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', str(path),
                        '--camera', '/Probe', '-w', '640', str(archive), str(frame)],
                       timeout=20, check=True)
        with Image.open(frame) as image:
            rgb = np.array(image.convert('RGB'))
        if rgb.shape != (320, 640, 3):
            raise ValueError('Unexpected frame size')
        frames.append(rgb)
        centers = rgb[80::160, 80::160]
        print(name, [''.join(map(str, line.astype(int))) for line in centers[:, :, 0] > centers[:, :, 2]])
    changed = (frames[0] != frames[1]).any(axis=2)
    print('Changed pixels by band', changed.reshape(2, 160, 4, 160).sum(axis=(1, 3)))


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
