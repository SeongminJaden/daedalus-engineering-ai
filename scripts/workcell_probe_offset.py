"""Inspect fixed longitudinal offsets with the reduced disk of the same ball."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_height import CENTER, probe, section, phases

PARENT = "d2ffec1d03cd7011ede5b56c1ad58e9e325b864bc1031ed30d6c1c6f60aed734"


def row(tri, dx):
    if abs(dx) >= probe.RADIUS:
        raise ValueError("Offset outside probe")
    x = CENTER[0]+dx
    radius = float(np.sqrt(probe.RADIUS**2-dx**2))
    windows = section(tri,x,radius)
    naive = section(tri,x)
    for lo,hi in windows:
        z = (lo+hi)/2
        y = probe.axial_hit(tri,np.array([x,CENTER[1],CENTER[2]+z]))
        if (CENTER[1]-y)**2+dx**2+z**2 > probe.RADIUS**2+1e-9:
            raise ValueError("Unconfirmed intersection")
    return dict(dx_mm=dx,windows_mm=windows,uncorrected_hit=bool(naive),
                phase_fraction_88=phases({x:windows},88)["fraction"])


def study(export):
    prior = probe.archive("workcell-web-400-probe-height.json",PARENT)
    identity,_ = probe.inputs()
    cases = {}
    for key,path in (("source",probe.ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = probe.scene(path,identity["sha256"][key])*1000
        tri = tri[((tri.min(axis=1)<=CENTER+20)&(tri.max(axis=1)>=CENTER-20)).all(axis=1)]
        samples = []
        for ref in prior["cases"][key]["samples"]:
            lift = ref["lift_um"]
            if lift not in (6,7,8):
                continue
            shifted = tri-[0.,lift/1000,0.]
            rows = [row(shifted,dx) for dx in (-.5,-.25,0.,.125,.25,.375,.5)]
            if rows[2]["windows_mm"] != ref["windows_mm"]:
                raise ValueError("Center control changed")
            if ref["gap_um"]>0 and any(r["windows_mm"] for r in rows):
                raise ValueError("Hit contradicts closest point")
            windows = [w for r in rows for w in r["windows_mm"]]
            common = phases({569:windows},88)
            samples.append(dict(lift_um=lift,gap_um=ref["gap_um"],rows=rows,
                                any_row_common_phase=common))
        cases[key] = samples
    return dict(schema="daedalus.probe_offset.v1",parent_sha256=PARENT,cases=cases,
                scope="One ball at X=569 mm. Per-row uniform lateral grid phase over 4 mm. "
                "Uncorrected control ignores the longitudinal curvature of the ball.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
