"""Quantize two calibrated silhouette scanlines at independent pixel phases."""
import hashlib
import json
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


def compare(data):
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
            for pitch in (5,10,25,50):
                bias = midpoints(bounds,pitch)-original.mean(axis=1)[:,None]
                shift = u*bias[:128,:,None,None]+v*bias[128:,None,:,None]
                gaps = (distance-shift@normals.T).min(axis=-1)-9980
                index = np.unravel_index(gaps.argmin(),gaps.shape)
                check = minimum_radius(triangles-shift[index])-9980
                if abs(check-gaps[index])>1e-6:
                    raise ValueError("Bore support and triangle projection disagree")
                rows.append(dict(band=name,model=label,pitch_um=pitch,min_gap_um=float(gaps[index]),
                                 interferences=int((gaps<0).sum()),worst_indices=list(map(int,index))))
    return dict(plan_sha256=hashlib.sha256(raw).hexdigest(),glb_sha256=hashlib.sha256(blob).hexdigest(),
                views=128,phases_per_camera=8,rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
