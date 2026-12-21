"""Conservative registration bounds and realizable yaw errors for paired tray marks."""
import json
import math

import numpy as np

from scripts.workcell_datum_budget import envelope, load, planes, read

PARENT = "ee8b6c95d6e99055a1fc22b3c417e9875d6244dfb5619da8427be7575e9c39ff"


def limits(span, error):
    """A disk around the measured difference vector gives the tangent angle."""
    if not (0 <= 2*error < span < math.inf):
        raise ValueError("A mark pair must have a resolvable baseline")
    yaw = math.asin(2*error/span)
    # Opposing endpoint errors realize the tangent with zero midpoint error.
    delta = error*np.array([-math.sin(yaw), math.cos(yaw)])
    return yaw, delta


def displacement_bound(span, error, radius):
    """Use the shared midpoint and half-difference error budget."""
    yaw, _ = limits(span, error)
    return error * math.hypot(1., 2*radius/(span*math.cos(yaw/2)))


def study():
    parent = json.loads(read("workcell-datum-budget-400.json", PARENT))
    sections = json.loads(read("workcell-ring-heights-400.json", parent["sections_sha256"]))
    contacts = json.loads(read("workcell-bore-contacts-v1.json", parent["contacts_sha256"]))
    layer = load(read("workcell-bushing-collision-v1.glb", contacts["collision_sha256"]))
    origin, normals, support = planes(next(iter(layer.geometry.values())))
    offsets = {r["name"]:np.array(r["offset_xz_m"]) for r in sections["rows"]
               if r["scene"]=="source" and r["method"]=="box"}
    names = sorted(offsets)
    points = np.array([layer.graph[k][0][[0,2],3]+origin+offsets[k] for k in names])
    trays = points.reshape(4,9,2)
    arms = (trays-trays.mean(axis=1, keepdims=True)).reshape(-1,2)
    error = parent["translation_limit_m"]
    cases = []
    for span in (.07, .14):
        yaw, delta = limits(span, error)
        c, s = math.cos(yaw), math.sin(yaw)
        rotation = np.array([[c,-s],[s,c]])
        rows = []
        for k, arm in zip(names, arms, strict=True):
            low, _, _ = envelope(normals, support, offsets[k], arm, yaw, error)
            actual = offsets[k] + (rotation-np.eye(2))@arm
            gap = min(support - normals@actual) - .00998
            centre_gap = min(support - normals@offsets[k]) - .00998
            coupled = centre_gap - displacement_bound(span, error, np.linalg.norm(arm))
            rows.append(dict(name=k, lower_um=low*1e6, coupled_lower_um=float(coupled*1e6),
                             tangent_um=float(gap*1e6)))
        cases.append(dict(span_m=span, max_yaw_rad=yaw, meets_yaw_limit=yaw<=parent["yaw_limit_rad"],
                          left_error_m=(-delta).tolist(), right_error_m=delta.tolist(), rows=rows))
    return dict(schema="daedalus.workcell_fiducial_budget.v1", parent_sha256=PARENT,
                point_error_m=error, minimum_span_m=2*error/math.sin(parent["yaw_limit_rad"]), cases=cases,
                scope="Two hypothetical marks symmetric about each tray centre along X. Independent "
                      "isotropic error disks. lower_um relaxes midpoint and yaw coupling. Tangent "
                      "columns use one attainable pair of errors per tray. Source geometry only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
