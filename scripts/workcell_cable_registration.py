"""Bound cable sweep contact under independent XYZ registration errors."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_cable_dwell import MIXED, archive
from scripts.workcell_cable_sweep import ROOT, SPEED, contacts, scene


ERROR_UM = [500, 50, 1000]


def study(export):
    prior = archive("workcell-web-400-cable-sweep.json", MIXED)
    cases = {}
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        triangles = scene(path, prior["sha256"][key])
        baseline, = [r for r in prior["rows"] if r["model"] == key and r["nominal_clearance_um"] == 100]
        lanes = []
        for i in range(8):
            z = .103-i*.009

            def sweep(sign):
                return contacts(triangles, z, .7701, margins=sign*np.array(ERROR_UM)/1e6)

            nominal = sweep(0)
            if nominal != baseline["lanes"][i]["intervals_s"]:
                raise ValueError("Unexpected nominal path")
            inner, outer = sweep(-1), sweep(1)
            lanes.append(dict(cable=i, certain_s=inner, nominal_s=nominal, possible_s=outer,
                              certain_length_mm=1000*SPEED*sum(b-a for a,b in inner)))
        cases[key] = lanes
    return dict(schema="daedalus.cable_registration.v1", parent_sha256=MIXED,
                xyz_error_um=ERROR_UM, nominal_clearance_um=100, cases=cases,
                scope="Axis-aligned tip under translation only. Inner contact holds for every "
                "offset. Outer contact permits some offset at that time. No contact response.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
