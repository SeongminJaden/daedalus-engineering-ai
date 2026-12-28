"""Check a frozen WEB rim-ray allocation against a separate registered GLB."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import workcell_bore_phase as phase
from scripts import workcell_rim_budget as budget

ROOT = budget.ROOT
PRIOR = phase.prior


def refinement(arcs, count, limit=4096):
    """Find the lowest passing integer multiple retaining all original rays."""
    if type(count) is not int or type(limit) is not int or not 1 <= count <= limit <= 4096:
        raise ValueError("Invalid rim budget")
    for n in range(count, limit + 1, count):
        if not phase.gaps(arcs, n):
            return dict(total=n, additional=n-count)
    return None


def check(mesh, bounds, count):
    axis = bounds.mean(axis=0)[[0, 2]]
    top, bottom = bounds[1, 1] + .003, bounds[0, 1] - .003
    bracket = PRIOR.entry_bracket(mesh.triangles, axis, radius_mm=9.98, top=top,
                                  bottom=bottom, tolerance=1e-9)
    if bracket is None:
        return dict(status="clear_travel", rays=count, depth_mm=None)
    floor = top - (bracket[0] + .05)/1000
    arcs = phase.rim_arcs(mesh, axis, .00998, floor)
    gaps = phase.gaps(arcs, count)
    dense = phase.gaps(arcs, 512)
    return dict(status="covered" if not gaps else "unresolved" if dense else "needs_refinement",
                rays=count, depth_mm=[d - 3 for d in bracket],
                uncovered_fraction=sum(b-a for a,b in gaps)*count/phase.TAU,
                uniform_512_covered=not dense, refinement=refinement(arcs, count))


def report(blob, expected):
    if sha256(blob).hexdigest() != expected:
        raise ValueError("Changed candidate")
    pin = PRIOR.pixels.archive("workcell-pin-visibility-400.json", PRIOR.PIN)
    raw = (ROOT / "complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest() != pin["source_sha256"] or pin["pin_diameter_mm"] != 19.96:
        raise ValueError("Changed source or gauge")
    source = PRIOR.pixels.labels.load(raw)
    counts = budget.report()["cases"][0]["rays"]
    scene = PRIOR.pixels.labels.load(blob)
    cases = {}
    for mesh in scene.dump():
        name = PRIOR.bushing_name(mesh)
        if name not in counts:
            continue
        if name in cases:
            raise ValueError("Repeated bushing")
        cases[name] = check(mesh, PRIOR.bounds(source, name), counts[name])
    if set(cases) != set(counts):
        raise ValueError("Incomplete bank")
    return dict(schema="daedalus.workcell_rim_transfer.v2", candidate_sha256=expected,
                source_sha256=pin["source_sha256"], allocation_parent_sha256=budget.PHASE,
                cases=cases, scope="Isolated surfaces at registered axes. A 50 micrometer depth "
                "bound on rim sampling applies only where a geometric contact exists. "
                "Refinement retains the phase origin and original rays up to 4096. "
                "No service execution or camera occlusion.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(json.dumps(report(args.candidate.read_bytes(), args.sha256), indent=2, sort_keys=True, allow_nan=False))
