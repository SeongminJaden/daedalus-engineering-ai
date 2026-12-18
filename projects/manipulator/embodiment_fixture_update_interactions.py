"""Paired rigid endpoint effects of two frozen updates across development stations."""
import json
import math

from .embodiment_fixture_blend_matrix import ALL
from .embodiment_fixture_selection_audit import MATRIX_SHA
from .embodiment_fixture_wrench import frozen

FACTORIAL_SHA = "205bec93fd7eb02b50086c12443df117c30fd9c43a8811c12bf011faa8e7b334"
METRICS = ("position_norm_m", "angle_rad", "speed_m_s")


def difference(after, before):
    return None if after is None or before is None else after - before


def endpoint(row, mode):
    record = (row or {}).get(mode) or {}
    end = record.get("at_4s") or {}
    values = {}
    for key in METRICS:
        v = end.get(key)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0):
            raise ValueError("Invalid endpoint magnitude")
        values[key] = v if end.get("time_s") == 4. else None
    return dict(endpoint=values, dwell=(record.get("criterion") or {}).get("ever_qualified"))


def evaluate(rows):
    lookup = {}
    for row in rows:
        key = (row["task_id"], row["role"], row["velocity_phase"])
        if key not in ALL or key in lookup:
            raise ValueError("Unexpected or duplicate development cell")
        if row.get("transfer_and_fits_verified") is not True:
            raise ValueError("Unverified pairing")
        lookup[key] = row
    groups = []
    for task, phase in sorted({(t, p) for t, _, p in ALL}):
        arms = {}
        for role in ("baseline", "candidate"):
            row = lookup.get((task, role, phase))
            blend, late = (endpoint(row, mode) for mode in ("blended", "late_only"))
            effects = {k: difference(late["endpoint"][k], blend["endpoint"][k]) for k in METRICS}
            arms[role] = dict(cell_present=row is not None, blend=blend, replacement=late, replacement_minus_blend=effects)
        interaction = {k: difference(arms["candidate"]["replacement_minus_blend"][k],
                                     arms["baseline"]["replacement_minus_blend"][k]) for k in METRICS}
        groups.append(dict(task_id=task, velocity_phase=phase, arms=arms, candidate_minus_baseline_effect=interaction))
    signs = {}
    for k in METRICS:
        values = [g["candidate_minus_baseline_effect"][k] for g in groups]
        present = [v for v in values if v is not None]
        signs[k] = dict(positive=sum(v > 0 for v in present), negative=sum(v < 0 for v in present),
                        zero=present.count(0), missing=len(values)-len(present),
                        observed_both_signs=any(v < 0 for v in present) and any(v > 0 for v in present))
    return groups, signs


def study():
    matrix = frozen("embodiment-fixture-blend-matrix-v1.json", MATRIX_SHA)
    anchor = frozen("embodiment-fixture-tracked-factorial-v1.json", FACTORIAL_SHA)
    if matrix["split"] != "development" or anchor["split"] != "development":
        raise ValueError("Expected development data")
    groups, signs = evaluate(matrix["cases"])
    matched, = (g for g in groups if (g["task_id"], g["velocity_phase"]) == (anchor["task_id"], anchor["velocity_phase"]))
    for role, arm in matched["arms"].items():
        for mode in ("blend", "replacement"):
            expected = anchor["cases"][role+"_"+mode]
            if (any(arm[mode]["endpoint"][k] != expected["rigid_at_4s"][k] for k in METRICS)
                    or arm[mode]["dwell"] != expected["dwell"]["ever_qualified"]):
                raise ValueError("Endpoint differs from tracked factorial control")
    return dict(schema="daedalus.fixture_update_interactions.v1", split="development", matrix_sha256=MATRIX_SHA,
                factorial_sha256=FACTORIAL_SHA, anchor_endpoints_verified=True, groups=groups, interaction_signs=signs,
                scope="Four deterministic station/origin groups. Effects use 4 s rigid endpoint magnitudes. "
                      "A negative update effect means a lower endpoint magnitude with replacement. "
                      "A negative interaction means a smaller signed effect on the candidate. "
                      "Absent endpoints leave paired contrasts unassessed. Structural contrasts were evaluated "
                      "only in the separate row-02 zero-origin study. No new structural runs or measurements.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
