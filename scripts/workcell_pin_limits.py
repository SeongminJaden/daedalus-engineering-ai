"""Paired native tray diameter limits with identical synthetic marker measurements."""
import json
import numpy as np

from scripts.workcell_bore_reference import CENTRE, fixture, observe, select
from scripts.workcell_ring_center import load, planes, read

PARENT = "1555db4582aa0558efc2f75806f82eca8a2a93854689c37d0654aa3302146cf9"


def limits(mesh, commands):
    origin,normals,support = planes(mesh)
    distances = support - (commands-origin)@normals.T
    if np.any(distances<=0):
        raise ValueError("Pin axis outside bore")
    return distances.min(axis=1)*2e6


def study():
    archive = json.loads(read("workcell-instance-precision-400.json",PARENT))
    incident, = json.loads(read("workcell-visual-reference-400.json",archive["parent_sha256"]))["failures"]
    source = load(read("complex-workcell-001.glb",archive["source_sha256"]))
    digest,names,arms,_,_,_ = fixture()
    phases,points = observe(incident["width_px"],[20]*4)
    direct,_,centre,turn = select(points)
    if not direct.all() or digest!=archive["source_sha256"]:
        raise ValueError("Different marker gate or source")
    index, = np.flatnonzero((phases==incident["phase_px"]).all(axis=1))
    rows = []
    for r in archive["rows"]:
        mesh = source.geometry[r["name"]]
        x,z = arms[names.index(r["name"])]
        delta = (centre-CENTRE)*1e-6+(turn-1)*(x+1j*z)
        commands = mesh.bounds.mean(axis=0)[[0,2]]+np.column_stack((delta.real,delta.imag))
        if not np.allclose(commands[index],r["command_xz_m"],atol=1e-14,rtol=0):
            raise ValueError("Different failing placement")
        slip = limits(mesh,commands)
        rigid = limits(mesh,commands-[20e-6,0.])
        rows.append(dict(name=r["name"],slip_um=float(slip[index]),rigid_um=float(rigid[index]),
                         slip_min_um=float(slip.min()),rigid_min_um=float(rigid.min()),
                         slip_worst_phase=phases[slip.argmin()].tolist(),
                         rigid_worst_phase=phases[rigid.argmin()].tolist(),
                         slip_worst_command_m=commands[slip.argmin()].tolist(),
                         rigid_worst_command_m=(commands[rigid.argmin()]-[20e-6,0.]).tolist(),
                         slip_contacts=int((slip<=19960).sum()),rigid_contacts=int((rigid<=19960).sum())))
    return dict(schema="daedalus.workcell_pin_limits.v1",parent_sha256=PARENT,rows=rows,
                phase_px=incident["phase_px"],phase_count=len(phases),
                scope="Strict upper diameter in micrometres for a vertical pin. Same 20 micrometre "
                      "marker translation, source bores stationary or moving with the fixture. "
                      "All phases evaluated before registration rejection. No hardware tolerance claim.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
