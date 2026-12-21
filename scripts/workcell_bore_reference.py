"""Separate marker slip from rigid fixture translation using a bore observation."""
import json
import numpy as np

from scripts.workcell_mark_gate import CENTRE, fixture, observe, read, select

PARENT = "17d8675c1cb6043c0abafccb82152cc660653d6f5a1691d382dfc9079c3c0e7f"
GATE_UM = 10.


def classify(distance, radius):
    """All decisions possible over the full Euclidean measurement-error disk."""
    distance = np.asarray(distance)
    if not np.isfinite(radius) or radius < 0 or not np.isfinite(distance).all() or (distance<0).any():
        raise ValueError("Expected finite nonnegative bounds")
    return distance+radius <= GATE_UM, distance-radius > GATE_UM


def evaluate(geometry, centre, turn, motion):
    _,_,arms,offsets,normals,support = geometry
    residual = centre-CENTRE-motion
    delta = residual[:,None]*1e-6+(turn[:,None]-1)*(arms[:,0]+1j*arms[:,1])
    commands = offsets + np.stack([delta.real,delta.imag],axis=2)
    gaps = ((support-commands@normals.T).min(axis=2)-.00998)*1e6
    return residual, gaps


def study():
    ref = json.loads(read("workcell-mark-gate-400.json",PARENT))
    geometry = fixture()
    names = geometry[1]
    cases = []
    for width in (2048,4096):
        phases, observed = observe(width,[20]*4)
        direct, _, centre, turn = select(observed)
        if not direct.all():
            raise ValueError("Changed common-shift control")
        for label, motion in (("mark_slip",0.),("rigid_motion",20.)):
            residual, gaps = evaluate(geometry, centre, turn, motion)
            distance = abs(residual)
            contact = gaps<=0
            if label=="mark_slip":
                previous = next(r for r in ref["cases"] if r["width_px"]==width and r["case"]=="common")
                if contact.sum()!=previous["direct_contacts"]:
                    raise ValueError("Original common-shift contacts changed")
            bounds = []
            for radius in (0,5,8,10):
                accept,reject = classify(distance,radius)
                bounds.append(dict(radius_um=radius,always_accept=int(accept.sum()),always_reject=int(reject.sum()),
                    uncertain=int((~(accept|reject)).sum()),possibly_accepted_contacts=int(contact[~reject].sum())))
            cases.append(dict(width_px=width,case=label,translation_um=motion,contacts=int(contact.sum()),
                min_gap_um=float(gaps.min()),distance_um=[float(distance.min()),float(distance.max())],
                bounds=bounds))
    return dict(schema="daedalus.workcell_bore_reference.v1",parent_sha256=PARENT,
        threshold_um=GATE_UM,phase_count=len(phases),sites=len(names),cases=cases,
        scope="Same +20 micrometre marker observations in both scenarios. An independent translation "
              "measurement at the fixture centre is compared with the marker estimate. Error disk "
              "bounds apply per phase. No physical sensor, yaw correction or service output.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
