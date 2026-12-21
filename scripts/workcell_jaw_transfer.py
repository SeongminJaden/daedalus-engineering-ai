"""Transfer a fixed seven-site overlay to larger endpoint errors without reselection."""
import json

import numpy as np

from scripts.workcell_jaw_overlay import BOUND, FILE, choose, fixtures, lattice, load, midpoints, read

PARENT = "bde374c1210c58400176a25b4571cae29a94f18ce2ec4823294e385d6cbd1d69"
ERRORS = (5, 8, 10, 12, 14)


def evaluate(errors, jaw_scale=1, pin_scale=1):
    prior = json.loads(read("workcell-web-400-jaw-overlay.json", PARENT))
    full = load(read("workcell-bushing-collision-v1.glb", prior["layer_sha256"]))
    small = load(read(FILE, prior["overlay_sha256"]))
    selected = set(small.graph.nodes_geometry)
    if selected != set(prior["targets_um"]):
        raise ValueError("Overlay selection changed")
    origins = prior["origins_um"]
    def grid(radius, origin, scale):
        return lattice(radius*scale, np.array(origin)*scale)/scale

    grids = [(grid(BOUND, o, jaw_scale), grid(20, o, pin_scale)) for o in origins]
    failures = {e:{mode:{} for mode in prior["passes"]} for e in errors}
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        source = midpoints(full, name)
        if name in selected and (midpoints(small, name).tolist() != prior["targets_um"][name]
                                 or source.tolist() != prior["targets_um"][name]):
            raise ValueError("Decoded overlay changed")
        for idx, (jaws, pins) in enumerate(grids):
            gaps = (room-pins@normals.T).min(axis=1)
            for e in errors:
                status = {mode:choose(t, gaps, e, jaws=jaws, pins=pins)["status"]
                          for mode, t in (("export", target), ("full", source))}
                status["selective"] = status["full" if name in selected else "export"]
                for mode, reason in status.items():
                    if reason != "pass":
                        failures[e][mode].setdefault(name, {}).setdefault(reason, []).append(idx)
    rows = []
    for error, cases in failures.items():
        counts = {}
        for mode, sites in cases.items():
            totals = np.full(len(origins), 36)
            for reasons in sites.values():
                for indices in reasons.values():
                    totals[indices] -= 1
            counts[mode] = totals.tolist()
        if error == 5 and jaw_scale == pin_scale == 1 and counts != prior["passes"]:
            raise ValueError("Original coverage changed")
        rows.append(dict(error_um=error, passes=counts, failures=cases))
    return origins, sorted(selected), rows


def study():
    origins, selected, rows = evaluate(ERRORS)
    return dict(schema="daedalus.jaw_transfer.v1", parent_sha256=PARENT, origins_um=origins,
                selected=selected, rows=rows, scope="Fixed 5 µm grid, 80 µm travel and source pin "
                "facets. Independent endpoint error disks. Same fixture, new positioning assumptions. "
                "Each origin index refers to the common origins list.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
