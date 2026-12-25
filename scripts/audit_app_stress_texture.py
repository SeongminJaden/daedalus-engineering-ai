"""Screen texture registration and resolution on a supplied APP stress surface."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "artifacts/beta/app_workcell_stress"
MANIFEST_SHA = "7265f2c26aa68cbe7a1cd4a3974fb41d4ae937f7a3a23071343ac43d6ca7699a"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def reference(name):
    raw = (ROOT / "docs/physical_ai/app-stress-inputs-001.json").read_bytes()
    if digest(raw) != MANIFEST_SHA:
        raise ValueError("Stress manifest digest mismatch")
    manifest = json.loads(raw)
    rows = [r for r in manifest["cases"] if r["file"] == name]
    if len(rows) != 1:
        raise ValueError("Unknown stress source")
    blob = (DIRECTORY / rows[0]["file"]).read_bytes()
    if digest(blob) != rows[0]["sha256"]:
        raise ValueError("Stress source digest mismatch")
    return blob


def surface(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    nodes = list(scene.graph.nodes_geometry)
    if len(nodes) != 1:
        raise ValueError("Expected one surface")
    transform, name = scene.graph[nodes[0]]
    if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-10):
        raise ValueError("Unsupported surface transform")
    mesh = scene.geometry[name]
    uv = getattr(mesh.visual, "uv", None)
    image = getattr(getattr(mesh.visual, "material", None), "baseColorTexture", None)
    if uv is None or image is None or len(uv) != len(mesh.vertices):
        raise ValueError("Missing registered UV or base-color texture")
    if not np.isfinite(uv).all() or not np.isfinite(mesh.vertices).all():
        raise ValueError("Nonfinite surface")
    if np.any(uv < 0) or np.any(uv > 1):
        raise ValueError("UV outside supported unit square")
    return mesh, np.asarray(uv), image.convert("RGB")


def sample(image, uv):
    # Trimesh UV coordinates have their origin at the lower left.
    w, h = image.size
    return np.array([image.getpixel((int(np.clip(round(u*(w-1)), 0, w-1)),
                                     int(np.clip(round((1-v)*(h-1)), 0, h-1))))
                     for u, v in uv], dtype=float)



def texture_patches(reference_image, candidate_image):
    """Compare encoded image patches at fixed normalized image coordinates."""
    ref = np.asarray(reference_image.convert("RGB"))
    cand = np.asarray(candidate_image.convert("RGB"))
    h, w = ref.shape[:2]
    ch, cw = cand.shape[:2]
    if min(h, w, ch, cw) < 32:
        raise ValueError("Texture patches require dimensions of at least 32")
    patches = []
    for fy in (.25, .5, .75):
        for fx in (.25, .5, .75):
            cx, cy = int(fx*w), int(fy*h)
            xs = np.arange(cx-8, cx+8)
            ys = np.arange(cy-8, cy+8)
            # Match reference pixel centers in normalized image coordinates.
            cxs = np.minimum(cw-1, ((xs+.5)*cw/w).astype(int))
            cys = np.minimum(ch-1, ((ys+.5)*ch/h).astype(int))
            a = ref[ys[:, None], xs[None, :]].astype(float)
            b = cand[cys[:, None], cxs[None, :]].astype(float)
            # Mean encoded RGB is a diagnostic scalar, not linear luminance.
            ga, gb = a.mean(axis=2), b.mean(axis=2)
            edges_a = np.concatenate((np.diff(ga, axis=0).ravel(), np.diff(ga, axis=1).ravel()))
            edges_b = np.concatenate((np.diff(gb, axis=0).ravel(), np.diff(gb, axis=1).ravel()))
            patches.append(dict(reference_center_px=[cx, cy],
                                rgb_mae=float(np.abs(a-b).mean()),
                                signed_edge_mae=float(np.abs(edges_a-edges_b).mean()),
                                source_edge_strength=float(np.abs(edges_a).mean()),
                                supplied_edge_strength=float(np.abs(edges_b).mean())))
    return patches

def compare(name, candidate, tolerance_levels):
    if not np.isfinite(tolerance_levels) or tolerance_levels < 0:
        raise ValueError("Expected nonnegative finite RGB tolerance")
    source = reference(name)
    ref_mesh, ref_uv, ref_image = surface(source)
    mesh, uv, image = surface(candidate)
    # Compare at actual candidate vertices near a fixed grid, using the source's
    # own spatially nearest UV. The distance check prevents shifted geometry
    # from silently becoming a valid texture registration.
    points = np.array([[(i+.37)/17, (j+.61)/17] for i in range(17) for j in range(17)])
    _, indices = cKDTree(mesh.vertices[:, :2]).query(points)
    xy = mesh.vertices[indices, :2]
    distance, ref_indices = cKDTree(ref_mesh.vertices[:, :2]).query(xy)
    observed = sample(image, uv[indices])
    expected = sample(ref_image, ref_uv[ref_indices])
    delta = np.max(np.abs(observed-expected), axis=1)
    uv_error = np.linalg.norm(uv[indices]-ref_uv[ref_indices], axis=1)
    return dict(schema="daedalus.app_stress_texture.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), source_dimensions=list(ref_image.size),
                supplied_dimensions=list(image.size), probes=len(points),
                max_xy_registration_mm=float(distance.max()*1000),
                max_uv_error=float(uv_error.max()), max_rgb_error=float(delta.max()),
                image_patches=texture_patches(ref_image, image),
                probes_above_rgb_tolerance=int((delta>tolerance_levels).sum()),
                tolerance_rgb_levels=tolerance_levels,
                scope="Nearest-vertex spatial texture screen. Check geometry and UV registration separately. "
                      "Image patches compare normalized image coordinates independently of UV mapping. "
                      "Encoded RGB samples do not certify rendering, mipmaps or surface accuracy.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_name")
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance-levels", type=float, required=True)
    args = p.parse_args()
    print(json.dumps(compare(args.source_name, args.candidate.read_bytes(), args.tolerance_levels),
                     indent=2, allow_nan=False))
