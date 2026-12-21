"""Estimate a marker agreement threshold on three trays and score the fourth."""
import json
import numpy as np

from scripts.workcell_pin_limits import CENTRE, fixture, limits, load, observe, read, select
from scripts.workcell_visual_reference import RINGS, estimates

PARENT = "4c40155d32d210658eefa38d4edbe62c7d0521bc90e713c897156d0083fe2de7"


def choose(training):
    """Largest integer threshold up to 10 µm without any accepted training contacts."""
    return next((k for k in range(10,0,-1) if all(t[k]["contacts"]==0 for t in training)),0)


def native_gaps(source, names, arms, tray, residual, turn):
    """Signed radial gaps in µm, one row per phase and one column per bore."""
    gaps = []
    for j in range(9*tray, 9*tray+9):
        mesh = source.geometry[names[j]]
        delta = residual*1e-6 + (turn-1)*complex(*arms[j])
        commands = mesh.bounds.mean(axis=0)[[0,2]] + np.column_stack((delta.real, delta.imag))
        gaps.append((limits(mesh, commands)-19960)/2)
    return np.column_stack(gaps)


def study():
    baseline = json.loads(read("workcell-pin-limits-400.json",PARENT))
    rings = json.loads(read("workcell-ring-center-400.json",RINGS))
    digest,names,arms,_,_,_ = fixture()
    if digest != rings["source_sha256"] or names != [f"bushing-{i}-{j}" for i in range(4) for j in range(9)]:
        raise ValueError("Changed fixture")
    source = load(read("complex-workcell-001.glb",digest))
    offsets = estimates(rings,names,"export")["median"]
    results = []
    for width in (2048,4096):
        phases,points = observe(width,[20]*4)
        direct,_,centre,turn = select(points)
        if not direct.all():
            raise ValueError("Changed marker decisions")
        tables = []
        for tray,(dx,dz) in enumerate(offsets):
            rows = [dict(limit_um=k,slip=0,rigid=0,contacts=0) for k in range(11)]
            for mode,motion in (("slip",0),("rigid",20)):
                residual = centre-CENTRE-motion
                distance = abs(residual-complex(dx,dz))
                gaps = native_gaps(source, names, arms, tray, residual, turn)
                contacts = (gaps <= 0).sum(axis=1)
                if mode=="rigid" and contacts.any():
                    raise ValueError("Rigid control has contact")
                if mode=="slip" and tray==2 and width==2048 and contacts.sum()!=sum(
                        r["slip_contacts"] for r in baseline["rows"]):
                    raise ValueError("Different tray-2 control")
                for row in rows[1:]:
                    accepted = distance<=row["limit_um"]
                    row[mode] = int(accepted.sum())
                    row["contacts"] += int(contacts[accepted].sum())
            tables.append(rows)
        for held,table in enumerate(tables):
            threshold = choose([t for i,t in enumerate(tables) if i!=held])
            results.append(dict(width_px=width,held_tray=held,selected=table[threshold],grid=table))
    return dict(schema="daedalus.workcell_tray_threshold.v1",parent_sha256=PARENT,
                ring_sha256=RINGS,results=results,phases_per_tray=len(phases),
                scope="Exploratory leave-one-tray-out comparison on the same archived export. "
                      "Median inner rings, native source collision, 19.960 mm pin. Zero withholds all. "
                      "Slip and rigid counts are accepted tray phases. Contacts count individual pins.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
