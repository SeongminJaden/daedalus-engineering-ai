"""Test whether shallow entry predicts full pin passage at the 36 registered bore positions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.measure_bushing_entry_depth import entry_bracket
from scripts.workcell_bore_contacts import ROOT, ROSTER, load, planes, replay

CONTACT_SHA256 = "573466f9e311fbc072f7e6bf3bc84fac16ab4d7ac413b00d9ac8d325eac6348d"


def classify(bracket, depth_mm):
    if bracket is None or depth_mm <= bracket[0]:
        return "clear"
    if depth_mm >= bracket[1]:
        return "contact"
    return "unresolved"


def approach(mesh, offset, *, radius_mm=9.98):
    center = mesh.bounds.mean(axis=0)[[0, 2]]
    face = mesh.bounds[1, 1]
    travel = entry_bracket(mesh.triangles, center + offset, radius_mm=radius_mm,
                           top=face + .003, bottom=mesh.bounds[0, 1] - .003, tolerance=1e-8)
    return None if travel is None else [d - 3 for d in travel]


def study(candidate=None):
    if candidate is None:
        raw = (ROOT/"workcell-bore-contacts-v1.json").read_bytes()
        if sha256(raw).hexdigest() != CONTACT_SHA256:
            raise ValueError("Unexpected job 400 contact archive")
        contacts = json.loads(raw)
    else:
        contacts, _ = replay(candidate, candidate=True)
    layer = (ROOT/"workcell-bushing-collision-v1.glb").read_bytes()
    if sha256(layer).hexdigest() != contacts["collision_sha256"]:
        raise ValueError("Collision layer changed")
    mesh = next(iter(load(layer).geometry.values()))
    planes(mesh)
    rows = []
    for c in contacts["cases"]:
        bracket = approach(mesh, np.asarray(c["offset_xz_m"]))
        rows.append(dict(name=c["name"], axis=c["axis"], depth_bracket_mm=bracket,
                         mid_bore_contact=bool(c["contacts"])))
    counts = {}
    for kind in ("source", "visual"):
        group = [r for r in rows if r["axis"] == kind]
        if len(group) != 36 or {r["name"] for r in group} != ROSTER:
            raise ValueError("Missing or repeated axis")
        counts[kind] = []
        for depth in (.5, .75, .9, 1.):
            states = [classify(r["depth_bracket_mm"], depth) for r in group]
            counts[kind].append(dict(depth_mm=depth, clear=states.count("clear"),
                                     unresolved=states.count("unresolved"),
                                     clear_then_blocked=sum(s=="clear" and r["depth_bracket_mm"] is not None
                                                            for s,r in zip(states,group))))
    return dict(schema="daedalus.workcell_bore_entry.v1", visual_sha256=contacts["visual_sha256"],
                collision_sha256=contacts["collision_sha256"], matches_web_400=contacts["matches_web_400"],
                diameter_mm=19.96, depth_origin="Upper collision mesh face, positive downwards",
                scope="Continuous rigid sweep with fixed parallel axis. No force or compliance model.",
                counts=counts, cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
