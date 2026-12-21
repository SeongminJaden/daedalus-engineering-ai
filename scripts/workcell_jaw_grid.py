"""Search bounded grid commands for sequential jaw and source-pin operations."""
import json

import numpy as np

from scripts.workcell_jaw_pin import ANGLES, AXES, CENTRES_M, approach, load, planes, read

PARENT = "cb180075636f9a5027ae33db6551947038381e2154180bed5301a46dcc9d2edd"
STEP = 5
BOUND = 150
TRAVEL = 80


def lattice(bound, origin=(0, 0)):
    phase = np.asarray(origin)%STEP
    ticks = np.arange(-bound-STEP, bound+STEP+1, STEP)
    points = np.stack(np.meshgrid(ticks, ticks), axis=-1).reshape(-1, 2) + phase
    return points[(points**2).sum(axis=1) <= bound**2]


JAWS = lattice(BOUND)
PINS = lattice(20)


def choose(target, gaps, error, *, jaws=JAWS, pins=PINS, axes=AXES):
    # Unit normals make the support of the isotropic error disk exactly its radius.
    peaks = abs(jaws@axes.T-target).max(axis=1)
    jaw = np.flatnonzero(peaks+error <= 100)
    pin = np.flatnonzero(gaps >= 1+error)
    if not len(jaw) or not len(pin):
        return dict(status="no_jaw" if not len(jaw) else "no_pin")
    delta = jaws[jaw, None]-pins[pin]
    squared = (delta**2).sum(axis=2)
    # Prefer maximum pin clearance among equally short moves.
    best = np.argwhere(squared == squared.min())
    a, b = best[gaps[pin[best[:, 1]]].argmax()]
    j, p = jaw[a], pin[b]
    distance = float(np.sqrt(squared[a, b]))
    worst = distance+2*error
    return dict(status="pass" if worst <= TRAVEL else "travel_limit",
                jaw_um=jaws[j].tolist(), pin_um=pins[p].tolist(),
                jaw_peak_um=float(peaks[j]+error), pin_gap_um=float(gaps[p]-error),
                shift_um=distance, worst_shift_um=worst)


def fixtures():
    prior = json.loads(read("workcell-web-400-jaw-separation.json", PARENT))
    parent = json.loads(read("workcell-web-400-jaw-pin.json", prior["parent_sha256"]))
    fits = json.loads(read("workcell-web-400-jaw-center.json", parent["parent_sha256"]))
    archive = json.loads(read("workcell-web-400-jaw-angles.json", fits["prior_sha256"]))
    scene = load(read("complex-workcell-001.glb", archive["source"]["sha256"]))
    for name in sorted(fits["source"]):
        _, i, k = name.split("-")
        nominal = np.array(CENTRES_M[int(i)])*1000 + np.array([int(k)%3-1, 1-int(k)//3])*70
        mesh = scene.geometry[name]
        origin, normals, support = planes(mesh)
        offset = (nominal-origin*1000)*1000
        room = support*1e6-9980-normals@offset
        for key in ("source", "export"):
            target = 1000*np.array([archive[key]["contacts"][name][f"{ang}deg_24mm"] for ang in ANGLES])
            yield name, key, target, mesh, offset, normals, room


def study():
    rows = []
    for name, key, target, mesh, offset, normals, room in fixtures():
        gaps = (room-PINS@normals.T).min(axis=1)
        for error in (0, 2, 5):
            result = choose(target, gaps, error)
            if "pin_um" in result:
                point = np.array(result["pin_um"])
                direction = normals[np.argmin(room-normals@point)]
                if approach(mesh, (point+offset+direction*error)*1e-6) is not None:
                    raise ValueError("Worst facet witness failed the pin sweep")
            rows.append(dict(name=name, jaws=key, error_um=error, **result))
    return dict(schema="daedalus.jaw_grid.v1", parent_sha256=PARENT, rows=rows,
                step_um=STEP, jaw_radius_um=BOUND, pin_radius_um=20, travel_limit_um=TRAVEL,
                scope="Independent planar error disks around commanded positions. Minimum nominal "
                      "shift with worst-case travel including both errors. Sequential static poses only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
