"""Test whether the attached bench masks the detached-rail depth error in WEB job 400."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_detached_rail_depth import DATA, rail_images


def compare(directory):
    hashes = json.loads((DATA / "workcell-web-400-rail-bench-contact.json").read_text())["sha256"]
    reference = {}
    rows = []
    for asset, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[asset]:
            raise ValueError("Unexpected job 400 geometry")
        parts = {mesh.metadata["name"]: mesh for mesh in trimesh.load_scene(path, process=False).dump()}
        for name, z in (("rail-0", .015), ("rail-1", -.415)):
            target = dict(shape=(1220, 20), pitch=.001)
            rail_front, rail_both = rail_images([(name, parts[name])], z, **target)
            rail = rail_front if asset == "source" else rail_both
            bench_front, bench_both = rail_images([("bench", parts["bench"])], z, **target)
            # The same first hit must be visible under either bench culling convention.
            np.testing.assert_allclose(bench_front, bench_both, atol=1e-9, rtol=0)
            assembled = np.minimum(rail, bench_front)
            if not np.isfinite(assembled).all() or not np.isfinite(rail).all():
                raise ValueError("Incomplete rail or assembled image")
            if asset == "source":
                reference[name] = rail, assembled
            ref_rail, ref_assembled = reference[name]
            rows.append(dict(asset=asset, rail=name, samples=rail.size,
                             strictly_occluded_by_bench=int((bench_front < rail).sum()),
                             detached_over_30mm=int((rail-ref_rail > .03).sum()),
                             assembled_over_30mm=int((assembled-ref_assembled > .03).sum()),
                             max_abs_assembled_change_mm=float(abs(assembled-ref_assembled).max()*1000)))
    return dict(job=400, sha256=hashes, pitch_mm=1, shape_rows_cols=[20, 1220], rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    print(json.dumps(compare(parser.parse_args().workcell), indent=2, allow_nan=False))
