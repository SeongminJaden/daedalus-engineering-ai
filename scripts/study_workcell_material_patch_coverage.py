"""Measure sparse material-probe sensitivity to a localized synthetic texture fault."""
import json

import numpy as np

from scripts import review_workcell_material_surface as surface
from scripts import study_workcell_packed_material as material

# Fixed texture rectangle, expressed in texels with exclusive upper bounds.
PATCH = (64, 48, 80, 64)
COUNTS = (8, 32, 64)
WEIGHTS = np.array([[.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])


def fault(source):
    doc, _ = material.parse(source)
    mat = doc["materials"][-1]
    index = mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    image = doc["textures"][index]["source"]
    pixels = material.pattern()
    x0, y0, x1, y1 = PATCH
    pixels[y0:y1, x0:x1, 1] = 255
    return material.replace_image(source, image, pixels)


def score(uv, a, b):
    delta = np.abs(material.sample(uv, *a[2:])-material.sample(uv, *b[2:]))
    changed = delta > 1/255 + 1e-12
    return dict(samples=len(uv), changed_samples=changed.sum(axis=0).tolist(),
                mean_absolute_error=delta.mean(axis=0).tolist())


def pixel_location(uv, center):
    """Find a triangle and barycentric weights for a wrapped texel center."""
    for shift in range(int(np.floor(uv[:, :, 0].min()))-1, int(np.ceil(uv[:, :, 0].max()))+2):
        point = center + [shift, 0]
        a = uv[:, 0]
        e, f = uv[:, 1]-a, uv[:, 2]-a
        v = point-a
        det = e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]
        valid = np.abs(det) > 1e-12
        u = np.divide(v[:, 0]*f[:, 1]-v[:, 1]*f[:, 0], det, out=np.zeros_like(det), where=valid)
        w = np.divide(e[:, 0]*v[:, 1]-e[:, 1]*v[:, 0], det, out=np.zeros_like(det), where=valid)
        hits = valid & (u >= 0) & (w >= 0) & (u+w <= 1)
        if hits.any():
            i = int(np.flatnonzero(hits)[0])
            return i, np.array([1-u[i]-w[i], u[i], w[i]])
    return None


def pixel_witness(uv, center):
    location = pixel_location(uv, center)
    if location is None:
        return None
    index, weights = location
    return (weights @ uv[index])[None, :]


def texture_witness(a, b):
    """Find a changed texel without using the authored fault coordinates."""
    if a[2] is None or b[2] is None or a[2].shape != b[2].shape:
        raise ValueError("Expected matching packed texture dimensions")
    h, w = a[2].shape[:2]
    y, x = np.indices((h, w))
    centers = np.column_stack(((x.ravel()+.5)/w, (y.ravel()+.5)/h))
    delta = np.abs(material.sample(centers, *a[2:])-material.sample(centers, *b[2:]))
    changed = np.flatnonzero((delta > 1/255 + 1e-12).any(axis=1))
    for index in changed[:64]:
        uv = pixel_witness(a[1], centers[index])
        if uv is not None:
            return dict(changed_texels=len(changed), texel_xy=[int(index % w), int(index // w)],
                        score=score(uv, a, b))
    return dict(changed_texels=len(changed), texel_xy=None, score=None)


def audit():
    source, _ = material.build()
    candidate = fault(source)
    da, ba = material.parse(source)
    db, bb = material.parse(candidate)
    nodes = {}
    for name in material.texture.bank.NAMES[:12]:
        a, b = material.binding(da, ba, name), material.binding(db, bb, name)
        if not np.array_equal(a[0], b[0]) or not np.array_equal(a[1], b[1]):
            raise ValueError("Fault changed geometry or UV")
        dense = np.einsum("ij,njk->nik", WEIGHTS, a[1]).reshape(-1, 2)
        nodes[name] = dict(reference=score(dense, a, b),
                           texture_guided_witness=texture_witness(a, b),
                           sparse={str(n): score(surface.probes(a[0], a[1], n)[2], a, b) for n in COUNTS})
    return dict(schema="daedalus.workcell_material_patch_coverage.v1",
                source_sha256=material.digest(source), candidate_sha256=material.digest(candidate),
                patch_xyxy=PATCH, channels=["roughness", "metalness", "occlusion"], nodes=nodes,
                scope="Authored texture fault with unchanged geometry and UVs. Dense triangle samples "
                      "are a finite reference, not exhaustive texel coverage. Texture-guided review "
                      "compares matching packed images and searches up to 64 changed texels for a "
                      "mapped witness. No service output or rendered lighting is evaluated.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
