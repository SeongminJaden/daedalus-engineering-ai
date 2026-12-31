"""Run beside grip-finish-001.glb and .usdz with Pillow and usdcat on PATH."""
import io
import json
import math
from pathlib import Path
import re
import struct
import subprocess
from zipfile import ZipFile

from PIL import Image


def slopes(blob, gain, bias):
    image = Image.open(io.BytesIO(blob)).convert('RGB')
    if image.size != (96, 32):
        raise ValueError('Review changed normal map resolution before comparison')
    angles = []
    pixels = image.get_flattened_data() if hasattr(image, 'get_flattened_data') else image.getdata()
    for r, _, b in pixels:
        x = gain[0] * r / 255 + bias[0]
        z = gain[2] * b / 255 + bias[2]
        angles.append(round(math.degrees(math.atan2(x, z)), 4))
    return angles


def check():
    raw = Path('grip-finish-001.glb').read_bytes()
    size, = struct.unpack_from('<I', raw, 12)
    doc = json.loads(raw[20:20+size])
    data = raw[28+size:]
    path = Path('grip-finish-001.usdz')
    stage = subprocess.check_output(['usdcat', '--flatten', path], text=True, timeout=15)
    matches = []
    with ZipFile(path) as archive:
        for mesh in doc['meshes']:
            name = mesh['name']
            index = mesh['primitives'][0]['material']
            tex = doc['materials'][index]['normalTexture']
            img = doc['images'][doc['textures'][tex['index']]['source']]
            view = doc['bufferViews'][img['bufferView']]
            start = view.get('byteOffset', 0)
            s = tex.get('scale', 1)
            expected = slopes(data[start:start+view['byteLength']], (2*s, 2*s, 2), (-s, -s, -1))

            node = stage.split(f'def Xform "{name}"', 1)[1].split('def Xform')[0]
            mat = re.search(r'material:binding = </Materials/(\w+)>', node)[1]
            block = stage.split(f'def Material "{mat}"', 1)[1].split('def Material')[0]
            shader = re.search(r'inputs:normal.connect = <[^>]+/(\w+).outputs:rgb>', block)[1]
            normal = block.split(f'def Shader "{shader}"')[1].split('}')[0]
            member = re.search(r'inputs:file = @.*?\[(.*?)\]@', normal)[1]
            vectors = [tuple(map(float, re.search(r'inputs:'+key+r' = \((.*?)\)', normal)[1].split(',')))
                       for key in ('scale', 'bias')]
            actual = slopes(archive.read(member), *vectors)
            changed = sum(a != b for a, b in zip(expected, actual))
            print(name, 'GLB', sorted(set(expected)), 'USDZ', sorted(set(actual)),
                  'different texels', changed)
            matches.append(expected == actual)
    if len(matches) != 3 or not all(matches):
        raise SystemExit('Horizontal tilt mismatch')


if __name__ == '__main__':
    check()
