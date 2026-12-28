"""Find counterexamples to monotone angular sampling on shifted bore controls."""
from hashlib import sha256
import json

from scripts import workcell_rim_transfer as transfer

phase = transfer.phase
SITE = "bushing-0-0"


def scan(arcs, limit=4096):
    # Only nested grids inherit coverage. Search all integer counts in order.
    first = next((n for n in range(1, limit+1) if not phase.gaps(arcs, n)), None)
    counts = {128, 256, 512, 1024, 2048, 4096}
    if first:
        counts.update((first, first + 1))
    rows = []
    for n in sorted(k for k in counts if k <= limit):
        gaps = phase.gaps(arcs, n)
        widest = max(gaps, key=lambda r: r[1]-r[0], default=None)
        rows.append(dict(rays=n, covered=not gaps, missed_phase_rad=sum(widest)/2 if widest else None,
                         uncovered_fraction=sum(b-a for a,b in gaps)*n/phase.TAU))
    return dict(first_covered=first, checks=rows)


def report():
    raw = (transfer.ROOT / "complex-workcell-001.glb").read_bytes()
    pin = transfer.PRIOR.pixels.archive("workcell-pin-visibility-400.json", transfer.PRIOR.PIN)
    if sha256(raw).hexdigest() != pin["source_sha256"]:
        raise ValueError("Changed source workcell")
    scene = transfer.PRIOR.pixels.labels.load(raw)
    box = transfer.PRIOR.bounds(scene, SITE)
    axis = box.mean(axis=0)[[0, 2]]
    rows = []
    for um in (17, 18, 20):
        mesh = scene.geometry[SITE].copy()
        mesh.apply_translation([um*1e-6, 0, 0])
        bracket = transfer.check(mesh, box, 128)["depth_mm"]
        floor = box[1, 1] - (bracket[0]+.05)/1000
        arcs = phase.rim_arcs(mesh, axis, .00998, floor)
        rows.append(dict(translation_x_um=um, depth_mm=bracket, **scan(arcs)))
    return dict(schema="daedalus.workcell_rim_alias.v1", source_sha256=pin["source_sha256"],
                site=SITE, limit=4096, rows=rows,
                scope="Synthetic translations of one isolated bushing. Coverage requires a rim "
                      "hit within 50 micrometers of the lower depth bound for every grid phase. "
                      "The first passing count applies only to this geometry.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
