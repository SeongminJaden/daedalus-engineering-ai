"""Quantize two calibrated silhouette scanlines at independent pixel phases."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.check_bushing_camera_fit import load_control
from scripts.check_bushing_silhouette import edges
from scripts.select_clearance_mesh import minimum_radius


def midpoints(bounds,pitch):
    phase = (np.arange(8)+.5)/8
    # Foreground pixels have centers inside the closed silhouette interval.
    lo = np.ceil(bounds[:,0,None]/pitch-phase)
    hi = np.floor(bounds[:,1,None]/pitch-phase)
    return ((lo+hi)/2+phase)*pitch


def coverage_midpoints(bounds,pitch,bits):
    """Invert linear edge-pixel coverage for two separated edges."""
    phase = (np.arange(8)+.5)/8
    levels = 2**bits-1
    # Pixel boundaries lie half a pitch before each pixel center.
    x = bounds[:,:,None]/pitch-phase+.5
    left = np.floor(x)
    fraction = x-left
    coverage = np.stack((1-fraction[:,0],fraction[:,1]),axis=1)
    measured = np.rint(coverage*levels)/levels
    reconstructed = left+np.stack((1-measured[:,0],measured[:,1]),axis=1)
    return (reconstructed.mean(axis=1)+phase-.5)*pitch


def compare(data,*,coverage=False):
    raw,plan,source,part,blob = load_control(data)
    axis = np.array([.8,-.55])
    triangles = (part.triangles[:,:,[0,2]]-axis)*1e6
    bore = (source.vertices.reshape(128,12,3)[:,10,[0,2]]-axis)*1e6
    tangent = np.roll(bore,-1,axis=0)-bore
    normals = np.column_stack((tangent[:,1],-tangent[:,0]))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    normals *= np.sign((normals*bore).sum(axis=1))[:,None]
    distance = (normals*bore).sum(axis=1)
    angles = np.arange(256)*180/256
    t = np.deg2rad(angles[:128])
    u = np.column_stack((np.cos(t),np.sin(t)))[:,None,None,:]
    v = np.column_stack((-np.sin(t),np.cos(t)))[:,None,None,:]
    rows = []
    for name in ("shoulder_bevel","top_bevel","barrel"):
        height = plan["rows"][0]["bands"][name]["height_m"]
        original = edges(source,height,angles)
        for label,bounds in (("source",original),("reduced",edges(part,height,angles))):
            for pitch,bits in product((5,10,25,50),(2,4,6,8) if coverage else (0,)):
                estimate = coverage_midpoints(bounds,pitch,bits) if coverage else midpoints(bounds,pitch)
                bias = estimate-original.mean(axis=1)[:,None]
                shift = u*bias[:128,:,None,None]+v*bias[128:,None,:,None]
                gaps = (distance-shift@normals.T).min(axis=-1)-9980
                index = np.unravel_index(gaps.argmin(),gaps.shape)
                check = minimum_radius(triangles-shift[index])-9980
                if abs(check-gaps[index])>1e-6:
                    raise ValueError("Bore support and triangle projection disagree")
                rows.append(dict(band=name,model=label,pitch_um=pitch,min_gap_um=float(gaps[index]),
                                 interferences=int((gaps<0).sum()),worst_indices=list(map(int,index))))
                if coverage:
                    rows[-1]["bits"] = bits
    return dict(plan_sha256=hashlib.sha256(raw).hexdigest(),glb_sha256=hashlib.sha256(blob).hexdigest(),
                views=128,phases_per_camera=8,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage",action="store_true")
    print(json.dumps(compare(Path("docs/physical_ai"),coverage=parser.parse_args().coverage),indent=2,allow_nan=False))
