"""Original synthetic worn steel inspection coupon, metres, Y up."""
from pathlib import Path
import hashlib

import numpy as np
from PIL import Image, ImageDraw
import trimesh


def artwork():
    """Deterministic brushed steel, oxidation spots and engraved-looking scratches."""
    rng = np.random.default_rng(39)
    h, w = 320, 640
    grain = rng.integers(-6, 7, (h, 1)) + rng.integers(-3, 4, (h, w))
    base = np.asarray([112, 119, 118]) + grain[:, :, None]
    image = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(image)
    for _ in range(90):
        x, y = rng.integers([0, 0], [w, h])
        r = int(rng.integers(2, 8))
        d.ellipse((x-r, y-r, x+r, y+r), fill=(103, 68, 45))
        d.line((x-r+1, y, x+r-1, y-1), fill=(146, 89, 52))
    for _ in range(120):
        x, y = rng.integers([0, 0], [w, h])
        d.line((x, y, x+int(rng.integers(4, 38)), y-2), fill=(166, 169, 162))
    d.rectangle((80, 64, 399, 79), fill=(236, 164, 36))
    d.polygon([(399, 51), (437, 71), (399, 91)], fill=(236, 164, 36))
    d.rectangle((126, 64, 133, 71), fill=(79, 64, 49))
    d.rectangle((480, 232, 535, 247), fill=(233, 235, 211))
    d.rectangle((480, 204, 495, 247), fill=(233, 235, 211))
    return image


def build():
    # Join corresponding outer and inner contours using radial rays
    # from the eccentric hole. Include exact rectangle corners in the contour.
    hole = np.array([-.048, .016])
    corners = np.array([[-.064, -.032], [.064, -.032], [.064, .032], [-.064, .032]])
    rel = corners-hole
    angles = np.unique(np.r_[np.arange(64)*np.pi/32, np.arctan2(rel[:, 1], rel[:, 0])%(2*np.pi)])
    angles = angles[np.r_[True, np.diff(angles) > 1e-10]]
    rays = np.column_stack((np.cos(angles), np.sin(angles)))
    limits = np.where(rays > 0, corners.max(0)-hole, corners.min(0)-hole)
    distance = np.divide(limits, rays, out=np.full_like(rays, np.inf),
                         where=np.abs(rays)>1e-14).min(axis=1)
    outside, inside = hole+distance[:, None]*rays, hole+.005*rays
    # Store the X/Z plane with +Z mapping down the source image.
    points = np.vstack([np.column_stack((ring[:, 0], np.full(len(ring), y), ring[:, 1]))
                        for ring, y in [(outside, .003), (inside, .003), (inside, 0), (outside, 0)]])
    n = len(angles)
    faces = []
    for ring in range(4):
        for i in range(n):
            j = (i+1)%n
            a, b = ring*n+i, ring*n+j
            c, d = ((ring+1)%4)*n+j, ((ring+1)%4)*n+i
            faces.extend([(a, c, b), (a, d, c)])
    mesh = trimesh.Trimesh(points, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    uv = np.column_stack(((points[:, 0]+.064)/.128, (.032-points[:, 2])/.064))
    color = artwork()
    pixels = np.asarray(color)
    packed = np.empty_like(pixels)
    packed[:] = [255, 110, 240]  # red unused; green roughness; blue metallic
    rust = (pixels[:, :, 0].astype(int) - pixels[:, :, 1]) > 20
    packed[rust] = [255, 225, 18]
    for paint in [(236,164,36), (233,235,211), (79,64,49)]:
        packed[(pixels == paint).all(axis=2)] = [255, 150, 0]
    mat = trimesh.visual.material.PBRMaterial(name="Machined steel with inspection paint",
        baseColorTexture=color, metallicRoughnessTexture=Image.fromarray(packed),
        metallicFactor=1.0, roughnessFactor=1.0)
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="Inspection plate", geom_name="Inspection plate")
    return scene.export(file_type="glb")


if __name__ == "__main__":
    out = Path("artifacts/beta/worn-plate-001/worn-plate.glb")
    raw = build()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.read_bytes() != raw:
        raise SystemExit("Existing artifact differs")
    out.write_bytes(raw)
    print(out, len(raw), hashlib.sha256(raw).hexdigest())
