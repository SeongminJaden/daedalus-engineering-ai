"""Test whether a shared normal map retains opposite authored bitangents."""
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, x, green in [('Left', -.06, 204), ('Middle', 0., 204), ('Control', .06, 51)]:
        normal = Image.new('RGB', (8, 8), (128, green, 230))
        material = trimesh.visual.material.PBRMaterial(
            metallicFactor=0., roughnessFactor=.8, normalTexture=normal)
        corners = np.array([[-24, -8, 0], [24, -8, 0], [24, 8, 0], [-24, 8, 0]])
        mesh = trimesh.Trimesh(corners / 1000 + [x, 0, 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0, 0], [1, 0], [1, 1], [0, 1]], material=material)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb', include_normals=True))
    for sign in (-1, 1):
        tangents = np.tile(np.array([1, 0, 0, sign], dtype='<f4'), (4, 1))
        for mesh in doc['meshes']:
            if (mesh['name'] == 'Middle') == (sign == 1):
                mesh['primitives'][0]['attributes']['TANGENT'] = len(doc['accessors'])
        doc['accessors'].append(dict(bufferView=len(doc['bufferViews']), componentType=5126,
                                     count=4, type='VEC4'))
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data),
                                       byteLength=tangents.nbytes, target=34962))
        data += tangents.tobytes()
    doc['buffers'][0]['byteLength'] = len(data)
    return encode(doc, data)


ARCHIVE_SHA256 = '06227e82bf468c307daf98f7165f4bc8182c3c432079442fca25839047e23b5e'


def replay(archive, out, expected=ARCHIVE_SHA256):
    """Measure paired Storm views of one digest-pinned WEB delivery."""
    import hashlib
    import subprocess

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError('Delivery digest mismatch. Review the archive before rendering.')
    print('Original' if digest == ARCHIVE_SHA256 else 'Candidate', digest)
    out.mkdir(exist_ok=False)
    for angle in (60, -60):
        layer = out / f'camera{angle}.usda'
        frame = layer.with_suffix('.png')
        layer.write_text(f"""#usda 1.0
def Camera "Probe" {{
    token projection = "orthographic"
    float horizontalAperture = 1.8
    float verticalAperture = 0.4
    float2 clippingRange = (0.01, 10)
    float xformOp:rotateX = {angle}
    double3 xformOp:translate = (0, 0, 1)
    uniform token[] xformOpOrder = ["xformOp:rotateX", "xformOp:translate"]
}}
""")
        subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', layer,
                        '--camera', '/Probe', '-w', '720', archive, frame], check=True, timeout=20)
        with Image.open(frame) as image:
            rgb = np.array(image.convert('RGB'))
            y = image.height // 2
            print(angle, [round(float(rgb[y-5:y+5, x-5:x+5].mean()), 2)
                          for x in (120, 360, 600)])


def source_slopes(raw):
    import io

    doc, data = parse(raw)

    def view(index):
        info = doc['bufferViews'][index]
        start = info.get('byteOffset', 0)
        return data[start:start + info['byteLength']]

    result = {}
    for mesh in doc['meshes']:
        prim, = mesh['primitives']

        def vectors(name, width):
            accessor = doc['accessors'][prim['attributes'][name]]
            return np.frombuffer(view(accessor['bufferView']), '<f4').reshape(-1, width)

        t = vectors('TANGENT', 4)
        n = vectors('NORMAL', 3)
        b = np.cross(n, t[:, :3]) * t[:, 3:]
        tex = doc['materials'][prim['material']]['normalTexture']['index']
        image = doc['images'][doc['textures'][tex]['source']]
        with Image.open(io.BytesIO(view(image['bufferView']))) as png:
            pixels = np.unique(np.array(png).reshape(-1, 3), axis=0)
        (x, y, z), = pixels / 127.5 - 1
        slopes = x*t[:, :3] + y*b + z*n
        np.testing.assert_allclose(slopes, np.tile(slopes[0], (4, 1)))
        result[mesh['name']] = float(np.degrees(np.arctan2(slopes[0, 1], slopes[0, 2])))
    return result


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?')
    parser.add_argument('out', type=Path, nargs='?')
    parser.add_argument('--candidate-sha256', help='Reviewed digest of a new export')
    args = parser.parse_args()
    if bool(args.archive) != bool(args.out) or (args.candidate_sha256 and not args.archive):
        parser.error('Rendering requires both an archive and a new output directory')

    path = Path('artifacts/beta/pad-hand-001/pad-hand-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    print(source_slopes(raw))
    if args.archive:
        replay(args.archive, args.out, args.candidate_sha256 or ARCHIVE_SHA256)
