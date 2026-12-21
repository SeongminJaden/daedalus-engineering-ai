"""Isolate one misplaced tray mark with three-point similarity fits."""
import json
import numpy as np

from scripts.workcell_third_mark import SPAN, SEED, mark_errors, fixture, read

PARENT = "6af6afda4d87b080b756566c70d8ae9d9a3da796395fc8b0257861ba66f6015e"
NOMINAL = np.array([-1,1,-1j,1j])*SPAN/2
CENTRE = 15000j


def isolate(points):
    """Return candidate masks, midpoint and unit rotation per omitted mark."""
    if points.ndim != 2 or points.shape[1]!=4 or not np.isfinite(points).all():
        raise ValueError("Expected four finite planar observations per phase")
    candidates, centres, rotations = [], [], []
    for omit in range(4):
        x = np.delete(NOMINAL,omit)
        y = np.delete(points,omit,axis=1)
        dx = x-x.mean()
        slope = (y @ dx.conj()) / np.vdot(dx,dx)
        intercept = y.mean(axis=1)-slope*x.mean()
        rms = np.sqrt(np.mean(abs(y-intercept[:,None]-slope[:,None]*x)**2,axis=1))
        scale = abs(slope)
        candidates.append((rms<=5.) & (scale>1e-12))
        divisor = np.where(scale>1e-12,scale,1.)
        centres.append(intercept/divisor)
        rotations.append(slope/divisor)
    return tuple(np.stack(v,axis=1) for v in (candidates,centres,rotations))


def study():
    parent = json.loads(read("workcell-third-mark-400.json",PARENT))
    _,names,arms,offsets,normals,support = fixture()
    rows = []
    for width in (2048,4096):
        _,lower = mark_errors(width,2,[[0,-SPAN/2]],SEED+1)
        _,upper = mark_errors(width,2,[[0,SPAN/2]],SEED+2)
        for ref in parent["cases"]:
            if ref["width_px"]!=width:
                continue
            left,right = ref["endpoint_shift_um"]
            actual = NOMINAL + [left,right,0,0]
            _,pair = mark_errors(width,2,[[actual[0].real,0],[actual[1].real,0]])
            noise = np.concatenate((pair,lower,upper),axis=1)
            points = (CENTRE+actual+noise[:,:,0]+1j*noise[:,:,1])*(1+ref["ppm"]*1e-6)
            mask, centres, rotations = isolate(points)
            count = mask.sum(axis=1)
            i,j = np.where(mask & (count==1)[:,None])
            delta = ((centres[i,j]-CENTRE)[:,None]*1e-6 +
                     (rotations[i,j]-1)[:,None]*(arms[:,0]+1j*arms[:,1]))
            commands = offsets + np.stack([delta.real,delta.imag],axis=2)
            gaps = ((support-commands@normals.T).min(axis=2)-.00998)*1e6
            rows.append(dict(width_px=width, case=ref["case"], unique=len(i),
                ambiguous=int((count>1).sum()), no_fit=int((count==0).sum()),
                omitted_counts=np.bincount(j,minlength=4).tolist(),
                contacts=int((gaps<=0).sum()), worst_gap_um=float(gaps.min()) if len(i) else None))
    return dict(schema="daedalus.workcell_four_marks.v1", parent_sha256=PARENT,
        sites=len(names), phase_count=parent["phase_count"], mark_order=["left","right","lower","upper"],
        cases=rows, scope="Synthetic isolated spots. One candidate required for recovery. Three-point "
        "RMS at most 5 micrometres. No command for zero or multiple candidates. Known optical origin.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
