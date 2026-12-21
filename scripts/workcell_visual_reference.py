"""Replay common marker slip with source or exported inner-ring reference points."""
import json
import numpy as np

from scripts.workcell_bore_reference import GATE_UM, evaluate, fixture, observe, read, select

RINGS = "4e0aa6025e0f85a17a56a7b9848025e8b8310e2c88ccc03d9001e22c8a11a221"
REFERENCE = "d03c578a06bea070c2781dc7e15c134008a16baafbde87570cb2efb444a7c704"


def estimates(archive, names, scene):
    rows = {(r["scene"],r["method"],r["name"]):np.array(r["offset_xz_m"]) for r in archive["rows"]}
    shift = np.array([rows[scene,"inner",k]-rows["source","box",k] for k in names])
    trays = shift.reshape(4,9,2)*1e6
    return dict(central=trays[:,4],median=np.median(trays,axis=1))


def study():
    rings = json.loads(read("workcell-ring-center-400.json",RINGS))
    parent = json.loads(read("workcell-bore-reference-400.json",REFERENCE))
    geometry = fixture()
    digest,names,_,_,_,_ = geometry
    if digest!=rings["source_sha256"] or names!=[f"bushing-{i}-{j}" for i in range(4) for j in range(9)]:
        raise ValueError("Changed tray registration")
    rows = []
    failures = []
    for width in (2048,4096):
        phases, points = observe(width,[20]*4)
        direct,_,centre,turn = select(points)
        if not direct.all():
            raise ValueError("Changed marker decisions")
        for case,motion in (("mark_slip",0.),("rigid_motion",20.)):
            residual,gaps = evaluate(geometry,centre,turn,motion)
            contacts = (gaps<=0).reshape(len(phases),4,9).sum(axis=2)
            control = next(r for r in parent["cases"] if r["case"]==case and r["width_px"]==width)
            if contacts.sum()!=control["contacts"]:
                raise ValueError("Changed insertion labels")
            for scene in ("source","export"):
                for method,delta in estimates(rings,names,scene).items():
                    accept = abs(residual[:,None]-(delta[:,0]+1j*delta[:,1]))<=GATE_UM
                    for i,j in np.argwhere(accept & (contacts>0)):
                        _,_,arms,offsets,_,_ = geometry
                        subset = slice(9*j,9*j+9)
                        e = residual[i]*1e-6+(turn[i]-1)*(arms[subset,0]+1j*arms[subset,1])
                        targets = offsets[subset]+np.stack([e.real,e.imag],axis=1)
                        failures.append(dict(width_px=width,case=case,scene=scene,method=method,
                            phase_px=phases[i].tolist(),tray=int(j),sites=names[subset],
                            marker_residual_um=[float(residual[i].real),float(residual[i].imag)],
                            bore_estimate_um=delta[j].tolist(),offsets_m=targets.tolist(),
                            gaps_um=gaps[i,subset].tolist()))
                    rows.append(dict(width_px=width,case=case,scene=scene,method=method,
                        accepted_by_tray=accept.sum(axis=0).tolist(),accepted=int(accept.sum()),
                        accepted_contacts=int(contacts[accept].sum()),
                        accepted_clear=int(9*accept.sum()-contacts[accept].sum())))
    return dict(schema="daedalus.workcell_visual_reference.v1",rings_sha256=RINGS,reference_sha256=REFERENCE,
                tray_phases=4*len(phases),threshold_um=GATE_UM,cases=rows,failures=failures,
                scope="Translation of mid-height inner fits relative to source box centres. One central "
                      "bore or coordinate median of nine per tray. Archived geometry with synthetic "
                      "camera residuals and motion. Contacts scored only on accepted tray phases.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
