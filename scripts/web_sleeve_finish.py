"""Synthetic bearing sleeve with axial roughness steps and a 16-bit finish ramp."""
from pathlib import Path

import cv2
import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    mesh = trimesh.creation.annulus(r_min=.021, r_max=.025, height=.064, sections=192)
    # The texture is invariant around the circumference.
    uv = np.column_stack((np.full(len(mesh.vertices), .5), mesh.vertices[:, 2] / .064 + .5))
    material = trimesh.visual.material.PBRMaterial(
        name='Ground steel', metallicFactor=1., roughnessFactor=1.)
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    doc, data = parse(mesh.export(file_type='glb', include_normals=True))
    green = np.r_[np.repeat([32, 96, 160, 224], 64) * 257, 20000 + np.arange(768)]
    bgr = np.full((1024, 16, 3), 65535, dtype=np.uint16)
    bgr[:, :, 1] = green[:, None]
    ok, png = cv2.imencode('.png', bgr)
    assert ok and np.array_equal(cv2.imdecode(png, -1), bgr)
    doc['images'] = [dict(bufferView=len(doc['bufferViews']), mimeType='image/png')]
    doc['textures'] = [dict(source=0)]
    doc['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture'] = dict(index=0)
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=png.nbytes))
    data += png.tobytes()
    doc['buffers'][0]['byteLength'] = len(data)
    return encode(doc, data)


def compare(source, delivery):
    """Compare raw green codes after checking USD connections separately."""
    from zipfile import ZipFile

    doc, data = parse(source)
    image, = doc['images']
    view = doc['bufferViews'][image['bufferView']]
    offset = view['byteOffset']
    with ZipFile(delivery) as archive:
        name, = [n for n in archive.namelist() if n.endswith('.png')]
        blobs = [data[offset:offset + view['byteLength']], archive.read(name)]
    a, b = [cv2.imdecode(np.frombuffer(blob, np.uint8), -1)[:, :, 1] for blob in blobs]
    if a.shape != (1024, 16) or a.shape != b.shape or a.dtype != np.uint16 or b.dtype != np.uint8:
        raise ValueError('Review changed dimensions or bit depth before comparison')
    return dict(control_errors=int(np.count_nonzero(a[:256] / 257 != b[:256])),
                ramp_levels=[len(np.unique(x[256:])) for x in (a, b)],
                high_byte_errors=int(np.count_nonzero((a >> 8) != b)),
                nearest_errors=int(np.count_nonzero(np.rint(a / 257) != b)),
                max_error=float(np.max(np.abs(a / 65535 - b / 255))))


if __name__ == '__main__':
    path = Path('artifacts/beta/sleeve-finish-001/sleeve-finish-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    if path.with_suffix('.usdz').exists():
        print(compare(raw, path.with_suffix('.usdz')))
