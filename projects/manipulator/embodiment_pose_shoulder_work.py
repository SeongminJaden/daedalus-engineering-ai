"""Estimate shoulder mechanical work on two nominal-length, 125 g timed pose traces.

The trapezoidal rule integrates sampled positive and negative joint power separately
within each interval. Absorbed work is reported as a positive magnitude. Regeneration,
electrical energy, drive losses and other axes are outside the modeled scope.
"""
import json
import math

from . import embodiment_pose_coexceedance_refinement as refined

PARENT = "embodiment-pose-coexceedance-refinement-v1.json"
SHA = "47c7c7046f2d4482317b902ae3e1babc320b62fa0f75d9a92fe21f1d6957b944"
FIELDS = ("positive_work_j", "absorbed_work_j", "net_work_j")


def integrate(rows):
    """One interval, increasing times; no connections across interval boundaries."""
    if len(rows) < 2 or len({r["interval"] for r in rows}) != 1:
        raise ValueError("Expected samples from one interval")
    power = [r["shoulder_torque_nm"] * r["shoulder_speed_rad_s"] for r in rows]
    dt = [b["time_s"]-a["time_s"] for a, b in zip(rows, rows[1:])]
    if not all(math.isfinite(x) for x in power) or not all(math.isfinite(t) and t > 0 for t in dt):
        raise ValueError("Invalid power or sample time")
    def area(values):
        return math.fsum(t*(left+right)/2 for t, left, right in zip(dt, values, values[1:]))
    return dict(positive_work_j=area([max(p, 0) for p in power]), absorbed_work_j=area([max(-p, 0) for p in power]),
                net_work_j=area(power))


def study():
    src = refined.wall.payload.load(PARENT, SHA)
    cases = []
    clock = None
    for c in src["cases"]:
        rows = c["samples"]
        current = [(r["interval"], r["grid_index"], r["time_s"]) for r in rows]
        if (refined.wall.demo._digest(rows) != c["samples_sha256"] or
                [(i, j) for i, j, _ in current] != [(i, j) for i in range(3) for j in range(129)]):
            raise ValueError("Unexpected source trace")
        if clock is not None and current != clock:
            raise ValueError("Designs have different sample times")
        clock = current
        grids = {}
        for n, stride in ((65, 2), (129, 1)):
            intervals = [integrate([r for r in rows if r["interval"] == i][::stride]) for i in range(3)]
            grids[str(n)] = dict(intervals=intervals, totals={k: math.fsum(v[k] for v in intervals) for k in FIELDS})
        triple = c["comparison"]["+".join(refined.coarse.FIELDS)]["fine_count"]
        cases.append(dict(wall_mm=c["wall_mm"], design_sha256=c["design_sha256"], samples_sha256=c["samples_sha256"],
                          joint_records_sha256=c["joint_records_sha256"], triple_exceedance_count=triple, grids=grids))
    thin, thick = sorted(cases, key=lambda c: c["wall_mm"])
    if [thin["wall_mm"], thick["wall_mm"]] != [3.5, 4] or thin["joint_records_sha256"] != thick["joint_records_sha256"]:
        raise ValueError("Unmatched design pair")
    return dict(schema="daedalus.pose_shoulder_work.v1", scope=__doc__, sources={PARENT:SHA},
                demo_id=src["demo_id"], split=src["split"], knots_sha256=src["knots_sha256"], payload_kg=src["payload_kg"],
                initial_seed_rad=src["initial_seed_rad"], clock_sha256=refined.wall.demo._digest(clock),
                exceedance_limits=src["limits"], cases=cases, four_minus_three_point_five_j={
                    k:thick["grids"]["129"]["totals"][k]-thin["grids"]["129"]["totals"][k] for k in FIELDS})


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
