"""Compare fixed and mesh-informed placement of eight axial inspection planes."""
import json
import numpy as np

from scripts.separator_envelope import DENSE_M, control, extremes, jackets, study as envelope
from scripts.separator_phase import OPENINGS_MM

SPAN = (min(DENSE_M),max(DENSE_M))
COUNT = 8


def positions(seeds,step_mm):
    def snap(x):
        return round(x*1000/step_mm)*step_mm/1000 if step_mm else float(x)
    xs = {snap(x) for x in seeds}
    while len(xs)<COUNT:
        limits = sorted(xs | set(SPAN))
        a,b = max(zip(limits,limits[1:]),key=lambda pair:pair[1]-pair[0])
        mid = snap((a+b)/2)
        if mid in xs:
            raise ValueError("Insufficient grid resolution")
        xs.add(mid)
    return sorted(xs)


def required(mesh,center,xs):
    # Include vertices exactly on a probe plane, even for tangencies.
    a,b = mesh.vertices[mesh.edges_unique].transpose(1,0,2)
    worst = 0.
    for x in xs:
        hit = ((a[:,0]<x)&(b[:,0]>x))|((a[:,0]>x)&(b[:,0]<x))
        i,j = a[hit],b[hit]
        cross = i[:,2]+(j[:,2]-i[:,2])*(x-i[:,0])/(j[:,0]-i[:,0])
        z = np.concatenate([cross,a[a[:,0]==x,2],b[b[:,0]==x,2]])
        if not len(z):
            raise ValueError("Missing probe section")
        worst = max(worst,float(abs(z-center).max())*2000)
    return worst


def study(blob):
    report = envelope(blob)
    truth = report["interior"]["fixed_required_mm"]
    meshes = jackets(blob)
    seeds = [float(p[0]) for mesh in meshes.values() for p in extremes(mesh,SPAN)]
    rows = []
    for step in (0,.1,1,5):
        for mode,initial in (("uniform",np.linspace(*SPAN,COUNT)),("extrema",seeds)):
            xs = positions(initial,step)
            values = {k:required(m,report["reference_z_m"][k],xs) for k,m in meshes.items()}
            peak = max(values.values())
            rows.append(dict(rule=mode,step_mm=step,x_m=xs,by_cable_mm=values,required_mm=peak,
                             underestimate_mm=truth-peak,
                             false_clear_openings_mm=[g for g in OPENINGS_MM if peak<=g<truth]))
    return dict(schema="daedalus.separator_probes.v1",source_sha256=report["source_sha256"],
                candidate_sha256=report["candidate_sha256"],continuous_required_mm=truth,
                openings_mm=OPENINGS_MM,rows=rows,
                scope="Eight common planes per rule on the interior span. Zero step means unsnapped. "
                      "Extrema use the candidate mesh before probing. Only the number of planes is matched.")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
