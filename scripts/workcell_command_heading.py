"""Check bounded errors in the XZ direction of a fixed lateral correction."""
import json
import math

import numpy as np

from scripts.workcell_command_slack import margin, travel
from scripts.workcell_bore_entry import approach

PARENT = "85c4bd2391e8f5acd22dd91fe3f41717ba4125e6c6b76eb5f3c9b55f920625fa"


def rotate(unit, theta):
    return math.cos(theta)*unit + math.sin(theta)*np.array([-unit[1], unit[0]])


def worst_angle(offset, motion, normals, support, bound):
    """Maximise each facet projection over the arc, including interior alignment."""
    if not 0 <= bound <= math.pi or np.linalg.norm(offset) == 0:
        raise ValueError("Undefined direction or angular bound")
    unit = -offset / np.linalg.norm(offset)
    tangent = np.array([-unit[1], unit[0]])
    angles = np.clip(np.arctan2(normals @ tangent, normals @ unit), -bound, bound)
    points = offset + motion*(np.cos(angles)[:, None]*unit + np.sin(angles)[:, None]*tangent)
    return float(angles[np.argmin(support - (normals * points).sum(axis=1))])


def study():
    parent = json.loads(travel.read("workcell-command-slack-400.json", PARENT))
    archive = json.loads(travel.read("workcell-bore-contacts-v1.json", travel.CONTACT_SHA256))
    axes = {c["name"]: np.asarray(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    mesh = next(iter(travel.load(travel.read("workcell-bushing-collision-v1.glb", archive["collision_sha256"])).geometry.values()))
    _, normals, support = travel.planes(mesh)
    rows = []
    for prior in parent["rows"]:
        offset = axes[prior["name"]]
        unit = -offset / np.linalg.norm(offset)
        motion = prior["command_um"] * 1e-6
        for bound in (0, 1, 5):
            angle = worst_angle(offset, motion, normals, support, math.radians(bound))
            point = offset + motion*rotate(unit, angle)
            limit, normal = margin(point, normals, support, travel.RADIUS)
            slack = limit - travel.ERROR_UM
            if not bound and abs(slack - prior["slack_um"]) > 1e-8:
                raise ValueError("Zero-angle control changed")
            contact = approach(mesh, point + normal * travel.ERROR_UM * 1e-6)
            if (contact is None) != (slack > 0):
                raise ValueError("Triangle and facet results disagree")
            rows.append(dict(name=prior["name"], command_um=prior["command_um"], bound_deg=bound,
                             worst_deg=math.degrees(angle), slack_um=slack, normal_xz=normal.tolist(),
                             first_contact_mm=contact))
    summary = []
    for bound in (0, 1, 5):
        cases = [r for r in rows if r["bound_deg"] == bound]
        worst = min(cases, key=lambda r: r["slack_um"])
        summary.append(dict(bound_deg=bound, blocked=sum(r["slack_um"] <= 0 for r in cases),
                            min_slack_um=worst["slack_um"], limiting_site=worst["name"]))
    return dict(schema="daedalus.workcell_command_heading.v1", parent_sha256=PARENT,
                error_um=travel.ERROR_UM, summary=summary, rows=rows,
                scope="Offline job 400 offsets. Bounded correction heading error and lateral disk. Pin stays vertical.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
