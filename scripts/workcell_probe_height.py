"""Resolve the fixed-row detection limit and actual ball separation at X=569 mm."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.triangles import closest_point

from scripts.workcell_probe_sections import probe, section, phases

PARENT = "e97483c5f08f41d70ff56660abebfc080f701f54b4268e96a4287718b268bcbe"
CENTER = np.array([569.,783.6,85.])


def bracket(predicate):
    """Bracket disappearance of a monotone predicate over a 10 µm lift."""
    lo,hi = 0.,10.
    if not predicate(lo) or predicate(hi):
        raise ValueError("Transition outside sweep")
    for _ in range(20):
        mid = (lo+hi)/2
        if predicate(mid):
            lo = mid
        else:
            hi = mid
    return [lo,hi]


def evaluate(tri, lift_um):
    shifted = tri-[0.,lift_um/1000,0.]
    points = closest_point(shifted,np.broadcast_to(CENTER,(len(tri),3)))
    distances = np.linalg.norm(points-CENTER,axis=1)
    if not np.isfinite(distances).all():
        raise ValueError("Nonfinite distance")
    i = distances.argmin()
    windows = section(shifted,569)
    return dict(lift_um=lift_um,gap_um=float((distances[i]-probe.RADIUS)*1000),
                nearest_dx_mm=float(points[i,0]-569),windows_mm=windows,
                phase_fraction_88=phases({569:windows},88)["fraction"])


def study(export):
    prior = probe.archive("workcell-web-400-probe-sections.json",PARENT)
    baseline = probe.archive("workcell-web-400-probe-standoff.json",probe.PARENT)
    identity,_ = probe.inputs()
    cases = {}
    for key,path in (("source",probe.ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = probe.scene(path,identity["sha256"][key])*1000
        tri = tri[((tri.min(axis=1)<=CENTER+20)&(tri.max(axis=1)>=CENTER-20)).all(axis=1)]
        if tri[:,:,1].max() >= CENTER[1]-.01:
            raise ValueError("Surface above lowest center")
        rows = [evaluate(tri,h) for h in (-10,-5,-1,0,1,2,3,4,5,6,7,8,9,10)]
        control = baseline["cases"][key][59]
        expected = prior["cases"][key]["contact_z_offsets_mm"].get("569",[])
        if (control["x_mm"] != 569 or abs(rows[3]["gap_um"]-1000*control["original"]["gap_mm"])>1e-7
                or rows[3]["windows_mm"] != expected):
            raise ValueError("Nominal control changed")
        cases[key] = dict(samples=rows)
        if key == "export":
            cases[key]["loss_brackets_um"] = dict(
                full_phase_88=bracket(lambda h: evaluate(tri,h)["phase_fraction_88"]==1),
                any_row_hit=bracket(lambda h: bool(evaluate(tri,h)["windows_mm"])),
                sphere_contact=bracket(lambda h: evaluate(tri,h)["gap_um"]<=0))
    return dict(schema="daedalus.probe_height.v1",parent_sha256=PARENT,cases=cases,
                scope="Nominal X=569 mm, Z=85 mm. Positive lift moves the probe upward. "
                "Floating-point transition brackets describe this mesh only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
