"""Compare centered and offset rigid pins in two pinned workcell meshes."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS, bore_radius


def gap(inner, offset, pin_radius=.00998):
    """Signed radial margin for a pin center inside a validated inner section."""
    inner, offset = np.asarray(inner, float), np.asarray(offset, float)
    if (inner.ndim != 3 or inner.shape[1:] != (2,2) or offset.shape != (2,)
            or not np.isfinite(inner).all() or not np.isfinite(offset).all()
            or not np.isfinite(pin_radius) or pin_radius <= 0):
        raise ValueError("Invalid section, offset or pin radius")
    a, d = inner[:,0]-offset, inner[:,1]-inner[:,0]
    length2 = np.einsum("ij,ij->i",d,d)
    if not len(a) or np.any(length2 <= 0):
        raise ValueError("Empty or degenerate section")
    # Reject centers outside the closed profile using the odd-even crossing rule.
    b = a+d
    crosses = (a[:,1]>0) != (b[:,1]>0)
    hits = a[crosses,0]-a[crosses,1]*d[crosses,0]/d[crosses,1]
    if (hits>0).sum()%2 != 1:
        return None
    t = np.clip(-np.einsum("ij,ij->i",a,d)/length2,0,1)
    return float((np.linalg.norm(a+t[:,None]*d,axis=1).min()-pin_radius)*1e6)


def audit():
    cases, centers = [], {}
    for filename, sha in PINS.items():
        path = ROOT / filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise ValueError("Changed workcell source")
        scene = trimesh.load_scene(path, process=False)
        names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("bushing-"))
        if len(names)!=36 or (centers and set(names)!=set(centers)):
            raise ValueError("Bushing roster mismatch")
        rows = []
        for name in names:
            transform, geom = scene.graph[name]
            if not np.allclose(transform,np.eye(4),atol=1e-12,rtol=0):
                raise ValueError("Unexpected transform")
            mesh = scene.geometry[geom]
            center = mesh.bounds.mean(axis=0)
            if name in centers:
                if not np.allclose(centers[name],center[[0,2]],atol=1e-7,rtol=0):
                    raise ValueError("Bushing axis moved")
            else:
                centers[name] = center[[0,2]]
            segments = trimesh.intersections.mesh_plane(mesh,[0,1,0],center)
            bore_radius(segments,centers[name])  # Validate a single closed inner section.
            points = segments[:,:,[0,2]]-centers[name]
            radii = np.linalg.norm(points,axis=2)
            inner = points[np.all((radii>.0098)&(radii<.0102),axis=1)]
            for offset_um in (0,17,18,19,20):
                for angle in ((0,) if offset_um==0 else range(0,360,45)):
                    theta = np.deg2rad(angle)
                    offset = offset_um*1e-6*np.array([np.cos(theta),np.sin(theta)])
                    clearance = gap(inner,offset)
                    rows.append(dict(node=name,offset_um=offset_um,heading_deg=angle,clearance_um=clearance))
        summary = []
        for offset in (0,17,18,19,20):
            values = [r["clearance_um"] for r in rows if r["offset_um"]==offset]
            known = [v for v in values if v is not None]
            summary.append(dict(offset_um=offset,samples=len(values),unresolved=len(values)-len(known),
                                nonpositive=sum(v<=0 for v in known),
                                minimum_um=min(known) if known else None, maximum_um=max(known) if known else None))
        cases.append(dict(file=filename,sha256=sha,summary=summary,rows=rows))
    return dict(schema="daedalus.complex_bore_eccentricity.v1",pin_diameter_mm=19.96,cases=cases,
                scope="Fixed common 001 axes, 36 mid-plane sections, eight offset headings. "
                      "Signed polygon-to-circle radial margins only. No insertion, tilt, "
                      "compliance or WEB output is measured.")


if __name__=="__main__":
    print(json.dumps(audit(),separators=(",",":"),allow_nan=False))
