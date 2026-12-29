"""Replay packed material samples for the December 29 WEB archive only."""
import hashlib
import io
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from scripts import study_workcell_packed_material as study
from scripts.check_workcell_usdz_pin import SOURCE, OUTPUT


def array(layer, key, width):
    raw = layer.split(' '+key+' = [')[1].split(']')[0]
    return np.fromstring(raw.replace('(', '').replace(')', ''), sep=',').reshape(-1, width)


def decode(model, key, channel):
    target = 'Texture_38_' + key
    shader = model.split(f'def Shader "{target}"')[1].split('}')[0]
    link = f'inputs:{key}.connect = </Materials/Material_40/{target}.outputs:{channel}>'
    if link not in model or 'Texture_38_false.png' not in shader or 'sourceColorSpace = "raw"' not in shader:
        raise ValueError(f'Unexpected {key} binding')

    def factor(name, default):
        match = re.search('inputs:'+name+r' = \(([^)]+)', shader)
        return float(match[1].split(',')['rgb'.index(channel)]) if match else default

    return factor('scale', 1), factor('bias', 0)


def compare(source, output):
    raw, packed = source.read_bytes(), output.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE or hashlib.sha256(packed).hexdigest() != OUTPUT:
        raise ValueError('Expected the registered workcell-orm-001 GLB and USDZ')
    doc, binary = study.parse(raw)
    weights = np.eye(3)*.4 + .2
    errors = []
    with ZipFile(io.BytesIO(packed)) as archive:
        model = archive.read('model.usda').decode()
        rgb = np.array(Image.open(io.BytesIO(archive.read('textures/Texture_38_false.png'))).convert('RGB'))
        channels = zip(['roughness', 'metallic', 'occlusion'], 'gbr')
        scale, bias = np.array([decode(model, k, c) for k, c in channels]).T
        for name in study.texture.bank.NAMES[:12]:
            pos, uv, mr, ao, factors = study.binding(doc, binary, name)
            np.testing.assert_array_equal(rgb, mr)
            np.testing.assert_array_equal(rgb, ao)
            block = model.split('def Xform "' + name.replace('-', '') + '"')[1].split('}')[0]
            if 'binding = </Materials/Material_40>' not in block:
                raise ValueError(f'Unexpected material on {name}')
            layer = archive.read(block.split('@./')[1].split('@')[0]).decode()
            faces = array(layer, 'faceVertexIndices', 3).astype(int)
            st = array(layer, 'primvars:st', 2)[faces]
            st[:, :, 1] = 1 - st[:, :, 1]
            np.testing.assert_allclose(array(layer, 'points', 3)[faces], pos, rtol=0, atol=1e-6)
            np.testing.assert_allclose(st, uv, rtol=0, atol=1e-6)
            reference = study.sample((weights@uv).reshape(-1, 2), mr, ao, factors)
            delivered = study.sample((weights@st).reshape(-1, 2), rgb, rgb, (1., 1., 1.))
            errors.append(delivered*scale + bias - reference)
    return np.vstack(errors)


if __name__ == '__main__':
    delta = compare(*map(Path, sys.argv[1:]))
    print(len(delta), delta.min(0), delta.max(0), abs(delta).mean(0))
    print(np.unique(delta.round(5), axis=0, return_counts=True))
