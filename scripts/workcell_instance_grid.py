"""Compare world rounding to rounding one shared bushing in its stored frame."""
import json
from hashlib import sha256

import numpy as np

from scripts.select_clearance_mesh import minimum_radius
from scripts.workcell_instances import verify
from scripts.workcell_reuse import LIMIT_M
from scripts.workcell_position_grid import ROOT, ROSTER, load, snap, trial

WORLD_SHA = "2c37df8fe90f61a6c2d15a2547f39e63f254fea2ee1277c642ae5a4d50f3aab9"


def expanded_gaps(shared, centers, pitch, phase):
    """Bake translations in float64 before snapping the identical prototype."""
    gaps = {}
    for name, center in centers.items():
        pose, key = shared.graph[name]
        mesh = shared.geometry[key]
        if key != "bushing-0-0" or not np.array_equal(pose[:3, :3], np.eye(3)):
            raise ValueError("Expected translated instances of one bushing")
        world = mesh.vertices[:, [0, 2]] + pose[[0, 2], 3]
        stored = snap(world, pitch, phase).astype(np.float32)
        projected = stored[mesh.faces] - center[[0, 2]]
        gaps[name] = 1e6 * (minimum_radius(projected) - .00998)
    return gaps


def study():
    archive = (ROOT / "workcell-position-grid-v1.json").read_bytes()
    original = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    ref = json.loads((ROOT / "workcell-reuse-001.json").read_bytes())
    if (sha256(archive).hexdigest() != WORLD_SHA or sha256(shared).hexdigest() != ref["sha256"]
            or sha256(original).hexdigest() != json.loads(archive)["source_sha256"]):
        raise ValueError("Unexpected comparison input")
    source = load(original)
    instances = load(shared)
    rows = verify(source, instances, placement_limit=LIMIT_M)
    centers = {k: source.geometry[k].bounds.mean(axis=0) for k in sorted(ROSTER)}
    local = {r["name"]: r["instanced_gap_um"] for r in rows}
    baseline = {r["name"]: r["source_gap_um"] for r in rows}
    worlds = json.loads(archive)["trials"]
    # 70 mm spacing is an integral number of 20, 40 and 80 um steps, but not 36.
    worlds.extend(trial(original, centers, baseline, 36, phase) for phase in (0, .5))
    pairs = []
    for world in worlds:
        prototype = trial(shared, centers, local, world["pitch_um"], world["phase"])
        a, b = set(world["blocked"]), set(prototype["blocked"])
        expanded = expanded_gaps(instances, centers, world["pitch_um"], world["phase"])
        pairs.append(dict(expanded_blocked=sorted(k for k, g in expanded.items() if g <= 0),
                          expanded_min_gap_um=min(expanded.values()), prototype=prototype, world_clear=world["closed_and_clear"],
                          world_min_gap_um=world["min_gap_um"], world_sha256=world["decoded_glb_sha256"],
                          blocked_only_world=sorted(a-b), blocked_only_prototype=sorted(b-a)))
    return dict(schema="daedalus.workcell_instance_grid.v1", world_archive_sha256=WORLD_SHA,
                source_sha256=sha256(original).hexdigest(), shared_sha256=ref["sha256"],
                max_bushing_shift_um=max(r["max_vertex_shift_um"] for r in rows), pairs=pairs,
                scope="Local decoded 19.96 mm pin controls on original axes. Each bound uses its own unsnapped mesh.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
