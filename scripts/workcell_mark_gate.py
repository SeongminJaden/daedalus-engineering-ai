"""Separate relative mark faults from a common translation of the entire pattern."""
import json
import numpy as np

from scripts.workcell_four_marks import CENTRE, NOMINAL, SEED, fixture, isolate, mark_errors, read
from scripts.workcell_third_mark import LIMIT, mismatch

PARENT = "80caf65b9380285362112809e38bb59b7128a6cf5bcf01d377a191d5cd9a5874"


def select(points):
    """Use the baseline unless its lower check fails. Require a unique recovery."""
    planar = np.stack([points[:,:3].real,points[:,:3].imag],axis=2)
    direct = mismatch(planar)<=LIMIT
    slope = (points[:,1]-points[:,0])/(NOMINAL[1]-NOMINAL[0])
    scale = abs(slope)
    direct &= scale>1e-12
    divisor = np.where(scale>1e-12,scale,1.)
    centre = points[:,:2].mean(axis=1)/divisor
    turn = slope/divisor
    mask, centres, rotations = isolate(points)
    recovered = (~direct) & (mask.sum(axis=1)==1)
    i,j = np.where(mask & recovered[:,None])
    centre[i],turn[i] = centres[i,j],rotations[i,j]
    return direct, recovered, centre, turn


def observe(width, shift):
    actual = NOMINAL+shift
    blocks = []
    for seed, subset in enumerate((actual[:2],actual[2:3],actual[3:])):
        phases, error = mark_errors(width,2,np.stack([subset.real,subset.imag],axis=1),SEED+seed)
        blocks.append(error[:,:,0]+1j*error[:,:,1])
    observed = CENTRE+actual+np.concatenate(blocks,axis=1)
    return phases, observed


def study():
    ref = json.loads(read("workcell-four-marks-400.json",PARENT))
    _, names, arms, offsets, normals, support = fixture()
    rows = []
    for width in (2048,4096):
        for label,shift in (("nominal",[0]*4),("right",[0,140,0,0]),
                            ("lower",[0,0,140,0]),("upper",[0,0,0,140]),
                            ("both",[-70,70,0,0]),("common",[20]*4)):
            phases, observed = observe(width,shift)
            direct, recovered, centre, turn = select(observed)
            valid = direct|recovered
            delta = (centre[:,None]-CENTRE)*1e-6+(turn[:,None]-1)*(arms[:,0]+1j*arms[:,1])
            commands = offsets+np.stack([delta.real,delta.imag],axis=2)
            gaps = ((support-commands@normals.T).min(axis=2)-.00998)*1e6
            rows.append(dict(case=label,width_px=width,shift_um=shift,direct=int(direct.sum()),
                recovered=int(recovered.sum()),withheld=int((~valid).sum()),
                direct_contacts=int((gaps[direct]<=0).sum()),recovered_contacts=int((gaps[recovered]<=0).sum()),
                minimum_um=float(gaps[valid].min()) if valid.any() else None))
    if len(names)!=ref["sites"] or len(phases)!=ref["phase_count"]:
        raise ValueError("Changed fixture or phase grid")
    return dict(schema="daedalus.workcell_mark_gate.v1",parent_sha256=PARENT,cases=rows,
                scope="Synthetic shifts along X in micrometres for left, right, lower and upper marks. "
                      "Source bores fixed. Lower check gates the direct pair. Fourth point used only "
                      "for recovery. No insertion scored on withheld phases.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
