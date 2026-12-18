"""Worst-case straight insertion of two round gauges on a rigid yawing carrier."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from scripts.dowel_registration import ARCHIVE
from scripts.paired_dowel_plate import HOLE_RADIUS, PIN_RADIUS, PITCH

# Illustrative engineering allowances in mm, not measured process capability.
STACK = dict(pin_pitch=.010, bore_pitch=.002, radial_loss=.002, translation=.001)


def bore_planes(blob):
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    pose, key = scene.graph["dowel-plate"]
    xyz = scene.geometry[key].copy().apply_transform(pose).vertices*1000
    top = np.unique(xyz[xyz[:, 2] > 0, :2], axis=0)
    bottom = np.unique(xyz[xyz[:, 2] < 0, :2], axis=0)
    if not np.array_equal(top, bottom) or len(np.unique(xyz[:, 2])) != 2:
        raise ValueError("Expected archived straight extrusion")
    planes = []
    for sign in (-1, 1):
        local = top-[0, sign*PITCH/2]
        ring = local[np.linalg.norm(local, axis=1) < 6]
        hull = ConvexHull(ring)
        if len(hull.vertices) != len(ring):
            raise ValueError("Nonconvex bore")
        planes.append((sign*hull.equations[:, :2], -hull.equations[:, 2]))
    return planes


def margin(yaw_deg, pitch, stack, planes=None):
    """Minimum slack in µm across both pins, all yaw signs and all allowance values."""
    if not 0 <= yaw_deg <= 90 or not np.isfinite(pitch) or pitch <= 0 or any(
            not np.isfinite(v) or v < 0 for v in stack.values()):
        raise ValueError("Invalid pose or tolerance")
    a = np.deg2rad(yaw_deg)
    loss = PIN_RADIUS+stack["radial_loss"]+stack["translation"]
    p = (pitch+np.array([-1., 1.])*stack["pin_pitch"])/2
    h = (PITCH+np.array([-1., 1.])*stack["bore_pitch"])/2
    if min(*p, *h) <= 0:
        raise ValueError("Nonpositive pitch")
    if planes is None:
        # Circular wall. The largest center distance occurs at a pitch corner.
        reach = np.hypot(p[:, None]*np.sin(a), p[:, None]*np.cos(a)-h)
        return float((HOLE_RADIUS-loss-reach.max())*1000)
    worst = np.inf
    for normal, distance in planes:
        # Project the carrier direction onto each outward wall normal.
        # The maximum is either the aligned direction or one yaw endpoint.
        x, y = normal.T
        support = np.where(y >= np.cos(a), 1., np.abs(x)*np.sin(a)+y*np.cos(a))
        reach = np.maximum(p[0]*support, p[1]*support)-np.minimum(h[0]*y, h[1]*y)
        worst = min(worst, float(np.min(distance-loss-reach)))
    return worst*1000


def envelope(pitch, stack, planes=None):
    def slack(angle):
        return margin(angle, pitch, stack, planes)
    low, high = 0., .1
    if slack(low) <= 0:
        bracket = None
    else:
        if slack(high) > 0:
            raise ValueError("Increase yaw search interval")
        while high-low > 1e-7:
            mid = (low+high)/2
            if slack(mid) > 0:
                low = mid
            else:
                high = mid
        bracket = [low, high]
    return dict(pin_pitch_mm=pitch, yaw_limit_bracket_deg=bracket,
                straight_um=round(slack(0), 6), at_002_deg_um=round(slack(.02), 6))


def study():
    scenarios = {"nominal":(60.080, dict.fromkeys(STACK, 0.)),
                 "stack":(60.080, STACK), "reduced_pitch":(60.075, STACK)}
    def evaluate(planes):
        return {k:envelope(p, s, planes) for k,(p,s) in scenarios.items()}
    meshes = {}
    with ZipFile(ARCHIVE) as z:
        for trial in json.loads(z.read("measurements.json"))["trials"]:
            name = trial["name"]
            blob = z.read(f"dowel-{name}.glb")
            digest = sha256(blob).hexdigest()
            if digest != trial["glb_sha256"]:
                raise ValueError("Control digest mismatch")
            meshes[name] = dict(sha256=digest, scenarios=evaluate(bore_planes(blob)))
    return dict(schema="daedalus.dowel_yaw.v1", allowances_mm=STACK, analytic=evaluate(None), meshes=meshes)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
