"""Compare the two WEB dial faces at texel centres with repeat wrapping."""
from pathlib import Path
import io
import argparse
import zipfile

import numpy as np
from PIL import Image

from scripts.web_dial import parse


def sample(texture, u, v):
    """OBJ bottom-origin UVs with repeat wrapping and nearest sampling."""
    height, width = texture.shape[:2]
    return texture[((1-v)%1*height).astype(int), (u%1*width).astype(int)]


def check(source, archive, *, strict=False):
    doc, data = parse(source.read_bytes())
    view = doc['bufferViews'][doc['images'][doc['textures'][0]['source']]['bufferView']]
    start = view.get('byteOffset', 0)
    ref = np.asarray(Image.open(io.BytesIO(data[start:start+view['byteLength']])).convert('RGB'))
    y, x = (np.indices((256, 256)) + .5) / 256
    expected = ref[(x*256).astype(int), ((1-y)*256).astype(int)]
    faces = []
    with zipfile.ZipFile(archive) as z:
        obj = z.read('dial-001.obj').decode()
        mtl = z.read('dial-001.mtl').decode()
        uv = np.array([line.split()[1:] for line in obj.splitlines() if line.startswith('vt ')], float)
        for name in ('rotated', 'baked'):
            part = obj.split('o '+name+'\n')[1].split('\no ')[0]
            material = part.split('usemtl ')[1].splitlines()[0]
            block = mtl.split('newmtl '+material+'\n')[1].split('\nnewmtl ')[0]
            image = block.split('map_Kd ')[1].splitlines()[0]
            texture = np.asarray(Image.open(io.BytesIO(z.read(image))).convert('RGB'))
            print(name, 'unchanged texture:', np.array_equal(texture, ref))
            vertices = np.array([l.split()[1:3] for l in part.splitlines() if l.startswith('v ')], float)
            # Fit the affine map from physical corners to submitted OBJ UV indices.
            corners = [token.split('/') for l in part.splitlines() if l.startswith('f ')
                       for token in l.split()[1:]]
            base = min(int(c[0]) for c in corners)
            xy = vertices[[int(c[0])-base for c in corners]]
            st = uv[[int(c[1])-1 for c in corners]]
            design = np.c_[xy, np.ones(len(xy))]
            matrix = np.linalg.lstsq(design, st, rcond=None)[0]
            np.testing.assert_allclose(design @ matrix, st, atol=1e-8)
            u, v = np.moveaxis(np.dstack((xy[:, 0].min()+x*.1, .05-y*.1, np.ones_like(x))) @ matrix, -1, 0)
            face = sample(texture, u, v)
            print(name, np.any(face != expected, axis=2).sum(), 'changed RGB pixels')
            faces.append(face)
    np.testing.assert_array_equal(faces[1], expected)
    if strict:
        np.testing.assert_array_equal(faces[0], expected)
    return Image.fromarray(np.hstack([expected, *faces]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--strict', action='store_true', help='Require both faces to match')
    args = parser.parse_args()
    check(args.source, args.archive, strict=args.strict).save(args.output)
