"""Intersect projected triangle half-planes with the encoder's circular read track."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_encoder_disk import SLOTS, transmission

RADIUS = 27.5
PITCH = 2*np.pi/SLOTS


def openings(mesh):
    """Return open intervals in slot periods, with the seam inside a tooth."""
    tri = mesh.triangles[:, :, [0, 2]] * 1000
    # Discard only triangles strictly inside the read circle or outside its box.
    keep = (np.linalg.norm(tri, axis=2).max(axis=1) >= RADIUS)
    keep &= (tri.min(axis=1) <= RADIUS).all(axis=1) & (tri.max(axis=1) >= -RADIUS).all(axis=1)
    tri = tri[keep]
    edge = np.roll(tri, -1, axis=1) - tri
    normal = np.stack((-edge[:,:,1], edge[:,:,0]), axis=2)
    length = np.linalg.norm(normal, axis=2)
    # Lines and points have zero angular measure.
    area = (normal[:,0] * (tri[:,2]-tri[:,0])).sum(axis=1)
    valid = (length.min(axis=1)>0) & (area!=0)
    normal = normal[valid] / length[valid,:,None] * np.sign(area[valid])[:,None,None]
    offset = (normal * tri[valid]).sum(axis=2) / RADIUS
    direction = np.arctan2(normal[:,:,1], normal[:,:,0])
    half = np.arccos(np.clip(offset, -1, 1))
    # Every edge line supplies up to two angular cuts. Membership is constant
    # between cuts, so one interior point is sufficient for the entire arc.
    seam = -.25*PITCH
    cuts = np.concatenate((direction-half, direction+half), axis=1)
    cuts = np.sort((cuts-seam)%(2*np.pi)+seam, axis=1)
    cuts = np.pad(cuts, ((0,0),(1,1)), constant_values=(seam,seam+2*np.pi))
    mid = (cuts[:,:-1]+cuts[:,1:])/2
    inside = (np.cos(mid[:,:,None]-direction[:,None,:]) >= offset[:,None,:]).all(axis=2)
    active = inside & (np.diff(cuts)>1e-13)
    lo, hi = cuts[:,:-1][active], cuts[:,1:][active]
    order = np.argsort(lo)
    lo, hi = lo[order], np.maximum.accumulate(hi[order])
    if not len(lo) or lo[0]>seam+1e-10 or hi[-1]<seam+2*np.pi-1e-10:
        raise ValueError("Expected a solid tooth across the angular seam")
    gaps = lo[1:]-hi[:-1] > 1e-10
    return np.column_stack((hi[:-1][gaps],lo[1:][gaps]))/PITCH


def phase_counts(arcs, samples, phases=64, *, offsets=None):
    counts = []
    if offsets is None:
        offsets = (np.arange(phases)+.5)/phases
    for offset in offsets:
        t = (np.arange(SLOTS*samples)+offset)/samples
        t = (t+.25)%SLOTS-.25  # Match the seam inside the last tooth.
        a = np.searchsorted(arcs.ravel(), t, side="right") % 2
        b = np.roll(a, samples//4)
        # Each isolated A or B edge counts once. Coincident edges are invalid.
        da, db = a-np.roll(a,1), b-np.roll(b,1)
        valid = (da==0) | (db==0)
        counts.append(int((da*(1-2*b)+db*(2*a-1))[valid].sum()))
    return {str(n):counts.count(n) for n in sorted(set(counts))}


def measure(path):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    arcs = openings(mesh)
    for n in (32,128):
        t = (np.arange(SLOTS*n)+.5)/n
        if not np.array_equal(np.searchsorted(arcs.ravel(),t)%2, transmission(mesh,RADIUS,n)):
            raise ValueError("Interval and point projections disagree")
    if len(arcs)!=SLOTS or not np.array_equal(np.floor(arcs.mean(axis=1)),np.arange(SLOTS)):
        raise ValueError("Expected one opening per period")
    widths = np.diff(arcs,axis=1).ravel()*PITCH*RADIUS*1000
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                width_um_range=[float(widths.min()),float(widths.max())],
                below_75_percent_nominal_um={str(i):float(v) for i,v in enumerate(widths)
                                             if v < .375*PITCH*RADIUS*1000},
                counts_by_samples={str(n):phase_counts(arcs,n) for n in (32,128)})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    results = dict(source=measure(root/"encoder-disk-001.glb"),job_615=measure(args.export))
    inventory = json.loads((root/"encoder-web-615.json").read_text())
    if any(row["sha256"]!=inventory[key]["sha256"] for key,row in results.items()):
        parser.error("File differs from job 615 inventory")
    print(json.dumps(results,indent=2))
