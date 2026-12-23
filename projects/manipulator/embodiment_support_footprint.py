"""Gravity-only whole-arm support polygon check for supplied horizontal point contacts.

CLI: python -m projects.manipulator.embodiment_support_footprint --contacts '[[0,0],[1,0],[0,1]]'
Coordinates are base-frame [X,Z] metres. Without --contacts the physical footprint is unassessed.
"""
import argparse
import json
import math

import numpy as np
from scipy.spatial import ConvexHull, QhullError
from core.assembly import gravity_vector
from core.assembly.statics import link_com_positions
from . import embodiment_independent_point_design as parent

SOURCE = ("embodiment-independent-point-design-v1.json","9e07e72c9d30da50ffe624804945d069edfa65b893e8aa557f7d4fcbb0281b91")
EDGE_EPS_M = 1e-12


def support_polygon(contacts):
    if contacts is None:
        return None
    points = np.asarray(contacts, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all():
        raise ValueError("Expected finite base-frame [X,Z] contact points in metres")
    points = np.unique(points, axis=0)
    if len(points) < 3:
        raise ValueError("At least three noncollinear contacts are required")
    try:
        hull = ConvexHull(points)
    except QhullError as exc:
        raise ValueError("Contacts do not define a resolved two-dimensional support polygon") from exc
    vertices = points[hull.vertices]  # CCW in the declared X/Z coordinate order
    return np.roll(vertices, -min(range(len(vertices)), key=lambda i:tuple(vertices[i])), axis=0)


def evaluate(com_m, mass_kg, contacts):
    center = np.asarray(com_m, dtype=float)
    if center.shape != (3,) or not np.isfinite(center).all() or not math.isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("Expected finite center of mass and positive mass")
    polygon = support_polygon(contacts)
    if polygon is None:
        return dict(status="unassessed_missing_contacts", signed_edge_margin_m=None, limiting_edges=[])
    point = center[[0,2]]
    weight = -mass_kg * gravity_vector()[1]
    edges = []
    for a,b in zip(polygon,np.roll(polygon,-1,axis=0),strict=True):
        vector = b-a
        inward = np.array([-vector[1],vector[0]])/np.linalg.norm(vector)
        margin = float(inward @ (point-a))
        edges.append(dict(edge_xz_m=[a.tolist(),b.tolist()],signed_edge_margin_m=margin,
                          signed_restoring_moment_nm=float(weight*margin)))
    minimum = min(e["signed_edge_margin_m"] for e in edges)
    status = "inside" if minimum > EDGE_EPS_M else "outside" if minimum < -EDGE_EPS_M else "boundary"
    return dict(status=status,signed_edge_margin_m=minimum,edges=edges,
                limiting_edges=[i for i,e in enumerate(edges) if abs(e["signed_edge_margin_m"]-minimum) <= EDGE_EPS_M])


def study(contacts=None):
    source = parent.prior.load(*SOURCE)
    bc = parent.prior.clone.bc
    density = source["density_kg_m3"]
    polygon = support_polygon(contacts)
    cases = []
    for c in source["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        mass = arm.total_mass_kg(density)
        if bc._digest(arm.model_dump(mode="json")) != c["design_sha256"] or mass != c["modeled_link_mass_kg"]:
            raise ValueError("Mass or design identity mismatch")
        rows, projections = [], []
        for r in c["rows"]:
            if bc._digest(["arm_base","m",r["goal_m"]]) != r["target_id"]:
                raise ValueError("Target lineage mismatch")
            entry = dict(target_id=r["target_id"],start_pair_id=r["start_pair_id"],source_status=r["position_status"],
                         q_sha256=None,modeled_com_m=None,support=None)
            rows.append(entry)
            q = r["q_rad"]
            if q is None:
                continue
            if r["position_status"] != "reached" or not arm.within_limits(q):
                raise ValueError("Unaccepted configuration")
            centers = link_com_positions(arm,q)
            com = sum(link.mass_kg(density)*centers[link.name] for link in arm.links)/mass
            projections.append(com[[0,2]])
            entry.update(q_sha256=bc._digest(q),modeled_com_m=com.tolist(),support=evaluate(com,mass,polygon))
        # Axis-aligned footprint centered at base X=Z=0: zero extra edge clearance.
        spans = (2*np.max(np.abs(projections),axis=0)).tolist() if projections else None
        cases.append(dict(design_sha256=c["design_sha256"],forearm_change_m=c["forearm_change_m"],
                          modeled_mass_kg=mass,zero_margin_centered_spans_xz_m=spans,rows=rows))
    return dict(schema="daedalus.support_footprint.v1",source=dict([SOURCE]),dataset_sha256=source["dataset_sha256"],
                checkpoint_sha256=source["checkpoint_sha256"],density_kg_m3=density,gravity_base_m_s2=gravity_vector().tolist(),
                support_polygon_xz_m=None if polygon is None else polygon.tolist(),edge_epsilon_m=EDGE_EPS_M,cases=cases,
                scope="Caller-supplied coplanar unilateral vertical contacts, rigid stock mass only, gravity-only static "
                      "equilibrium. Positive minimum signed edge margin places the gravity projection strictly inside "
                      "the hull. Boundary has zero tipping reserve. Restoring moments are positive inward. Centered spans "
                      "contain only the sampled reached projections. Physical support points, baseplate and drive masses, "
                      "anchoring, horizontal loads, bearing capacities, compliance and dynamics are unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contacts",type=json.loads,help="Array of base-frame [X,Z] contact locations in metres")
    args = parser.parse_args()
    print(json.dumps(study(args.contacts),indent=2,allow_nan=False))
