"""Closest-point measurements on the posed stock solids (OpenCascade millimetres)."""
from itertools import combinations
import math

CONTACT_TOL_M = 1e-8
VOLUME_TOL_M3 = 1e-15


def _measure(first, second):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    extrema = BRepExtrema_DistShapeShape(first, second)
    if not extrema.IsDone() or not extrema.NbSolution():
        raise ValueError("Could not compute closest stock points")
    distance = extrema.Value() * 1e-3
    witnesses = [[v * 1e-3 for v in p.Coord()] for p in
                 (extrema.PointOnShape1(1), extrema.PointOnShape2(1))]
    if not math.isclose(math.dist(*witnesses), distance, abs_tol=CONTACT_TOL_M):
        raise ValueError("Stock distance disagrees with its closest points")
    overlap = 0.
    status = "separated"
    if distance <= CONTACT_TOL_M:
        common = BRepAlgoAPI_Common(first, second)
        if not common.IsDone():
            raise ValueError("Stock intersection could not be evaluated")
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(common.Shape(), props)
        overlap = abs(props.Mass()) * 1e-9
        status = "overlap" if overlap > VOLUME_TOL_M3 else "within_contact_tolerance"
    return dict(distance_m=distance, witness_world_m=witnesses, overlap_volume_m3=overlap, status=status)


def stock_clearance(shapes, arm):
    """Check all non-neighbor pairs, preserving ties and the two witness points."""
    adjacent = {frozenset((j.parent, j.child)) for j in arm.joints if j.parent is not None}
    pairs = [dict(links=[a, b], **_measure(shapes[a], shapes[b]))
             for a, b in combinations(shapes, 2) if frozenset((a, b)) not in adjacent]
    closest = min(pair["distance_m"] for pair in pairs)
    return dict(contact_tolerance_m=CONTACT_TOL_M, overlap_volume_tolerance_m3=VOLUME_TOL_M3,
                min_distance_m=closest, closest_pairs=[pair["links"] for pair in pairs
                if pair["distance_m"] <= closest + CONTACT_TOL_M], pairs=pairs)


class StockClearanceRejected(ValueError):
    def __init__(self, assessment):
        self.assessment = assessment
        a, b = assessment["closest_pairs"][0]
        super().__init__(f"Nominal stock clearance rejected: {a} / {b}, "
                         f"minimum {assessment['measured_min_m']:.9g} m, "
                         f"required {assessment['required_min_m']:.9g} m")


def assess_clearance(measured, required_m):
    """Require physical separation and an inclusive distance threshold in metres."""
    failures = [p for p in measured["pairs"] if p["status"] != "separated" or p["distance_m"] < required_m]
    return dict(passes=not failures, required_min_m=required_m, measured_min_m=measured["min_distance_m"],
                spare_m=measured["min_distance_m"]-required_m, closest_pairs=measured["closest_pairs"],
                contact_tolerance_m=measured["contact_tolerance_m"], failed_pairs=failures)
